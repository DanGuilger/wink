# Packs Wink into a folder with Wink.exe, with Python and the interface inside.
# Run with `pnpm package`.

from PyInstaller.utils.hooks import copy_metadata

contents = Analysis(
    ["src/wink/__main__.py"],
    datas=[
        ("../frontend/dist", "wink/interface"),
        ("src/wink/wink.ico", "wink"),
        ("src/wink/news/technology.json", "wink/news"),
        *copy_metadata("wink"),
    ],
    excludes=["tkinter"],
)
program = EXE(
    PYZ(contents.pure),
    contents.scripts,
    exclude_binaries=True,
    name="Wink",
    icon="src/wink/wink.ico",
    console=False,
)
COLLECT(program, contents.binaries, contents.datas, name="Wink")
