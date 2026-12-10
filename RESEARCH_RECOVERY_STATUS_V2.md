# Research Recovery Status V2

## Phase 14C-1 result

Recovery was attempted read-only on 2026-12-09 from the normal Windows
process running in `C:\Users\chitr\cv-analyzer-ai`.

| Source | Result | Evidence |
|---|---|---|
| Local project | Accessible | `models/`, `reports/`, notebooks, source, and prior phase documentation were inspected |
| Google Drive File Stream process | Running | `GoogleDriveFS.exe` was observed at `C:\Program Files\Google\Drive File Stream\134.0.1.0\GoogleDriveFS.exe` |
| `G:` drive registration | Present | PowerShell exposed a `G:` drive with root `G:\` |
| `G:\` and `G:\My Drive\CV_Analyzer` | Blocked | Windows returned `Access is denied` for read-only existence/item checks |
| `/content/drive/MyDrive/CV_Analyzer` | Not mounted locally | This is a Colab path and is not available in the Windows workspace |

No permissions, ownership, credentials, Drive files, models, or application
files were changed. No bypass or elevated access was attempted.

## Recoverable local evidence

The local workspace contains the transferred model tree, `MODEL_REGISTRY.json`,
artifact transfer verification, runtime/dependency reports, feature reports,
the Phase 12A2 audit notebook, and source implementations. It does not contain
verified original training notebooks, dataset manifests, annotation guides,
license/consent records, leakage-safe split manifests, the exact training
lockfile, or autoencoder training-population/threshold provenance.

These are missing evidence items, not evidence that the original artifacts or
datasets are invalid. Existing model files remain frozen.

## Manual recovery procedure

Use the same ordinary Windows account that owns the mounted Drive:

1. Open the Google Drive for desktop tray menu and confirm the intended account
   is signed in and the Drive is online.
2. Open File Explorer and manually browse to `G:\My Drive\CV_Analyzer`.
3. If File Explorer can read it, copy only metadata or approved research
   manifests into a temporary review folder; do not copy datasets/checkpoints
   yet. Record source revision and SHA-256 values.
4. If File Explorer also reports access denied, verify Drive for desktop's
   streaming location and account, then restart Drive for desktop from its own
   user interface. Do not change NTFS permissions or take ownership.
5. If the folder is visible in the Drive web UI but not in the mounted drive,
   confirm the account and sharing scope, then reconnect that same account in
   Drive for desktop.
6. Re-run the read-only checks from the project terminal. Stop if access is
   still denied and provide the exact error and ordinary-user account context
   to the project owner.

Do not paste passwords, cookies, access tokens, or private Drive URLs into
reports or terminal output. Do not use administrator shells, ACL changes,
`takeown`, `icacls`, junctions, or undocumented bypasses.

## Current recovery gate

`drive_access_verified = false`. Benchmark templates can be validated now,
but no original dataset or training evidence may be promoted into a benchmark
until provenance and license records are recovered.
