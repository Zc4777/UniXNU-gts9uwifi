# 16 · root-image 路线：把根文件系统放进内存

UFS 那条路停在"UTP 引擎不取指"（见 `docs/15` §9），这里改走不依赖存储控制器的路：
**根镜像放内存，XNU 从内存里的块设备挂根**。

---

## 1. 为什么这条路可行（读了 XNU 源码之后）

`bsd/kern/imageboot.c` 的 `imageboot_setup()` 开头就有一句：

```c
if (rootvnode == NULL) {
    panic("imageboot_setup: rootvnode is NULL.");
}
```

所以 **imageboot 不能提供"第一个根"**——它是"已经有一个根之后再切换到 dmg"。
真正能让内核第一次挂上根的，是**一个块设备**（ramdisk）。

UniXNU 里正好有这个组件：**`RamBlock`**（`drivers/RamBlock`，`NativeRamBlock.cpp`），
文档里的定位是 *"RAM-backed block device and sparse seed storage"*、用于 *"the RAM-backed Data volume"*。
它从一段**内存里的 seed 镜像**构造一个磁盘，并对外发布 `IOBlockStorageDevice`。

链路因此是：

```
payload 里的 root image (seed)
   → DarwinBoot 把它留在内存并告知 base/size
   → NativeRamBlock 用 seed 建盘
   → XNU 把这个盘当根设备挂上（或 imageboot 再切到里面的 dmg）
```

---

## 2. 已经做完的（14:56）

- `board.toml`：`[components] include += "RamBlock"`，`[kernel] archives += "component:RamBlock"`；
- `configs/gts9uwifi_defconfig` 与 `.config`：`CONFIG_XNU_NATIVE_RAM_BLOCK=y`；
- `unixnu fetch` 拉下 `RamBlock` 仓库（写入 `unixnu.lock`）；
- `unixnu build kernel` **通过**（kernel exit 0），产物：

```
tree/build/ram-block/libRamBlock.a   303,296 字节
+ python3 .../build-arm-driver.py RamBlock
```

内核构建脚本在 `NATIVE_RAM_BLOCK=1` 且 `NATIVE_AES=1` 时会把它
`-Wl,-force_load` 进内核（`build-xnu-4k-baseline.sh` 第 718 行起），
也就是说 **RamBlock 现在已经在内核里了**。

> 踩坑记录：用 PowerShell `Set-Content` 改 `board.toml` 会写入 UTF-8 BOM，
> TOML 解析器报 `Invalid statement (at line 1, column 1)`。
> 正确做法是 `[System.IO.File]::WriteAllText(path, text, UTF8Encoding($false))`。

---

## 3. 还没做的（按顺序）

1. **找到 seed 的注入点**：`NativeRamBlock.cpp` 对外提供
   `native_ram_block_volume_seed(base, bytes, hash)` 一类的入口（第 377 行附近），
   调用方在 UniXNU 的 XNU 补丁或 DarwinBoot 里。要把 `[payload] data` 的镜像地址
   接到这个入口上（board.toml 里已经有 `[payload]` 段，可加 `data = "..."`）。
2. **准备一个最小可挂的根镜像**：APFS 或 HFS+，带
   `/sbin/launchd`、`/System/Library/...` 的最小骨架；内核侧 `com.apple.filesystems.apfs`
   已经在预链接 roots 里，所以 APFS 是可行的。
3. **让内核认它当根**：用 boot-arg（`rd=…` / `rootdev`）或在 `IOKitBSDInit` 的匹配里
   把 RamBlock 的盘指定为根；这一步要试，因为 XNU 默认只认 `IOMedia` 的 `Whole` 盘。
4. **再谈 imageboot**：等能挂上第一个根之后，才谈用 `imageboot` 切到真正的
   iPadOS 根/Data dmg（那一步才需要根镜像版本匹配、chunklist 等）。

---

## 4. 当前状态与产物

- 内核：带 `RamBlock` 的版本已编译通过（`kernel.macho` 见 `out/`）；
- **还没有做可刷镜像**——因为还没有 root image，刷了行为不变（仍然等根设备）；
- 既有可刷镜像不变：`out/boot-v2-payload.tar`（sha256 `f79b0ec3…`，UFS 那套的最新版）。

## 5. 下一步一句话

**先做第 1 步**：把 `[payload] data` 的镜像地址接到 `NativeRamBlock` 的 seed 入口，
然后随便给一个 64 MiB 的测试镜像（不用是 APFS），看内核里能不能出现一块新的 `IOMedia`。
这一步能验证"内存盘 → 块设备"的整条链路，而不必先做文件系统。
