# AppleKeyStoreState

Start with the [adaptation procedure](/porting/platform) for board inputs, source changes, build integration and verification order.

AppleKeyStore state queries and state hooks for the selected userland ABI.

[Source repository](https://github.com/UniXNU/AppleKeyStoreState).

The component handles AppleKeyStore selectors and the state callbacks used by the selected OS profile. Its runtime service and symbols are recorded in the catalog.

## Integration

The catalog records implementation scope, hardware and OS requirements, board dependencies, revision, build stage, outputs, and runtime identifiers. The selected profile orders build commands by dependency.

```sh
./unixnu build kernel -D ../UniXNU-sheng
```

[Component catalog](/reference/components)


Local gts9uwifi v60: explicit user authorization for the official unprotected/no-passcode development fixture. Board callbacks report sls3; no keys, protected keychain or passcode/file data protection are supplied. Official implementation remains unchanged; metadata registration is deferred and an existing AppleKeyStore is refused. Actual late objects are linked. Source-matched ASan/UBSan boundary and final build/package checks pass. Data, signed systems, original instructions, authentication and UFS are retained. Passcode-page progress and screen wake remain hardware pending.
