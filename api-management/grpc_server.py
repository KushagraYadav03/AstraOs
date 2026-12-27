"""Optional gRPC runtime for the AstraOS InferenceService."""
from __future__ import annotations

import concurrent.futures
try:
    import grpc
    _HAS_GRPC = True
except Exception:
    grpc = None
    _HAS_GRPC = False


def start_grpc_server(port: int = 50051):
    if not _HAS_GRPC:
        return None
    server = grpc.server(concurrent.futures.ThreadPoolExecutor(max_workers=8))
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    return server
