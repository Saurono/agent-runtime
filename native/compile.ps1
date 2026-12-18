$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$toolchain = rustc --print sysroot
$target = 'x86_64-pc-windows-msvc'
$linker = Join-Path $toolchain "lib\rustlib\$target\bin\rust-lld.exe"
if (!(Test-Path -LiteralPath $linker)) { throw 'MSVC Rust toolchain + rust-lld required' }
& rustc --edition 2021 --target $target --crate-name ar_lines --crate-type cdylib -C "linker=$linker" -C panic=abort -C opt-level=3 -C lto=fat -C codegen-units=1 -C link-arg=/NOENTRY -C link-arg=/NODEFAULTLIB -C link-arg=/BREPRO -C link-arg=/NOIMPLIB -C debuginfo=0 -o ar_lines.dll lines.rs
if ($LASTEXITCODE) {throw 'Failed to build Rust line filter'}
Get-FileHash -LiteralPath .\ar_lines.dll -Algorithm SHA256
