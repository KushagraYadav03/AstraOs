"""Optional gRPC runtime for the AstraOS InferenceService."""
from __future__ import annotations

import concurrent.futures
import threading
import time
from collections import deque

try:
    import grpc
    _HAS_GRPC = True
except Exception:
    grpc = None
    _HAS_GRPC = False


class ClientRateLimiter:
    def __init__(
        self,
        requests_per_minute: int = 120,
        window_seconds: float = 60.0,
        max_clients: int = 10_000,
    ):
        if requests_per_minute < 1:
            raise ValueError("requests_per_minute must be at least 1")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be greater than 0")
        if max_clients < 1:
            raise ValueError("max_clients must be at least 1")

        self._requests_per_minute = requests_per_minute
        self._window_seconds = window_seconds
        self._max_clients = max_clients
        self._requests: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, client_id: str) -> bool:
        now = time.monotonic()
        cutoff = now - self._window_seconds

        with self._lock:
            timestamps = self._requests.get(client_id)
            if timestamps is not None:
                while timestamps and timestamps[0] <= cutoff:
                    timestamps.popleft()
                if not timestamps:
                    del self._requests[client_id]
                    timestamps = None

            if timestamps is None:
                if len(self._requests) >= self._max_clients:
                    self._remove_expired_clients(cutoff)
                    if len(self._requests) >= self._max_clients:
                        return False
                timestamps = deque()
                self._requests[client_id] = timestamps

            if len(timestamps) >= self._requests_per_minute:
                return False

            timestamps.append(now)
            return True

    def _remove_expired_clients(self, cutoff: float) -> None:
        expired = [
            client_id
            for client_id, timestamps in self._requests.items()
            if not timestamps or timestamps[-1] <= cutoff
        ]
        for client_id in expired:
            del self._requests[client_id]


if _HAS_GRPC:
    class GrpcRateLimitInterceptor(grpc.ServerInterceptor):
        def __init__(self, requests_per_minute: int = 120):
            self._limiter = ClientRateLimiter(requests_per_minute)

        def intercept_service(self, continuation, handler_call_details):
            handler = continuation(handler_call_details)
            if handler is None:
                return None

            def enforce_limit(context):
                peer = context.peer() or "unknown"
                if peer.startswith(("ipv4:", "ipv6:")):
                    peer = peer.split(":", 1)[1].rsplit(":", 1)[0]
                if not self._limiter.allow(peer):
                    context.abort(
                        grpc.StatusCode.RESOURCE_EXHAUSTED,
                        "Rate limit exceeded; retry after the current 60-second window.",
                    )

            if handler.request_streaming and handler.response_streaming:
                def stream_stream(request_iterator, context):
                    enforce_limit(context)
                    return handler.stream_stream(request_iterator, context)

                return grpc.stream_stream_rpc_method_handler(
                    stream_stream,
                    request_deserializer=handler.request_deserializer,
                    response_serializer=handler.response_serializer,
                )

            if handler.request_streaming:
                def stream_unary(request_iterator, context):
                    enforce_limit(context)
                    return handler.stream_unary(request_iterator, context)

                return grpc.stream_unary_rpc_method_handler(
                    stream_unary,
                    request_deserializer=handler.request_deserializer,
                    response_serializer=handler.response_serializer,
                )

            if handler.response_streaming:
                def unary_stream(request, context):
                    enforce_limit(context)
                    return handler.unary_stream(request, context)

                return grpc.unary_stream_rpc_method_handler(
                    unary_stream,
                    request_deserializer=handler.request_deserializer,
                    response_serializer=handler.response_serializer,
                )

            def unary_unary(request, context):
                enforce_limit(context)
                return handler.unary_unary(request, context)

            return grpc.unary_unary_rpc_method_handler(
                unary_unary,
                request_deserializer=handler.request_deserializer,
                response_serializer=handler.response_serializer,
            )


def start_grpc_server(port: int = 50051, requests_per_minute: int = 120):
    if not _HAS_GRPC:
        return None
    server = grpc.server(
        concurrent.futures.ThreadPoolExecutor(max_workers=8),
        interceptors=(GrpcRateLimitInterceptor(requests_per_minute),),
    )
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    return server
