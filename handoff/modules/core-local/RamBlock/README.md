# RamBlock

RAM-backed block device and sparse seed storage.

used for the RAM-backed Data volume and the optional persistent overlay.

Build and interface details: [documentation](https://unixnu.com/drivers/ram-block). Component sources and dependencies: [catalog](https://unixnu.com/reference/components).

Host checks on Linux (gts9uwifi integration, 2026-11-10): sparse/parser, persistent overlay, direct disk oracle and 64 GiB SeedDisk tests pass with address/undefined sanitizers. The obsolete 2 GiB rejection in Test/sparse.cpp now checks above 1 TiB, with 3 GiB and exact 1 TiB positive boundaries. Test/seeddisk.cpp now actually checks repeated-import refusal. CommonCrypto test names are adapted to OpenSSL SHA256 on host only; production crypto is unchanged. A 3 GiB packed seed identity matches the Python packing tool. Hardware Data mount and persistence remain unverified.
