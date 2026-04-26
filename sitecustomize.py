import os


# Chroma imports OpenTelemetry protobuf modules during startup. Some hosted
# environments install a protobuf runtime that rejects older generated proto
# descriptors unless the pure-Python implementation is selected first.
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")
