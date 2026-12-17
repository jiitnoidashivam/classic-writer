# Building Classic Writer 2.0

Extract the archive into a fresh folder. Start in the folder containing Dockerfile. The source includes the editor, assets, packaging scripts and tests. Third-party runtimes and converters download at build time. Installation of the finished packages is offline.

## Windows, Linux or macOS with Docker Buildx

Use Linux containers with linux/amd64 support. Run in PowerShell or a terminal.

```sh
docker buildx build --platform linux/amd64 --output type=local,dest=dist .
```

Look in dist for ClassicWriter-2.0-Setup.exe, classic-writer_2.0.0-1_amd64.deb and SHA256SUMS.txt. The three Windows runtime folders are intermediate files. Only the selected runtime installs on a Windows PC.

For only the Windows installer and its checksum, run this instead.

```sh
docker buildx build --platform linux/amd64 --build-arg CW_BUILD_LINUX=0 --output type=local,dest=dist-windows .
```

The default build installs libc6-dev and checks the Linux launcher before packaging. Docker can reuse the existing dependency download layer when the previous build stopped at stdio.h.

## Direct Debian 13 amd64 build

Install the build packages listed in the Dockerfile using apt. Run the following as a regular user from the extracted source folder.

```bash
mkdir build && cd build
CW_BUILD_LINUX=1 bash ../windows/all.sh
```

The packages appear under build/output. Omit CW_BUILD_LINUX=1 for Windows only. The Linux builder reuses dictionaries, OCR data and fonts from the Windows staging directory. Use a new empty build directory for each run. If an upstream file changes, check it before modifying the hashes in windows/inputs.sha256 or windows/x86.sha256.

## Verification

The installer and Linux package were previously built directly on Linux. The top-level automation was updated to use the combined installer. The updated Docker and GitHub workflows have not been run end to end. Rebuilt binaries can have different hashes. The workflow under .github/workflows is manual and includes a Windows launch test. The legacy Windows versions need separate hardware or VM testing.
