# Packs Wink into a folder with Wink.exe, with Python and the interface inside.
# Run with `pnpm package`.

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

contents = Analysis(
    ["src/wink/__main__.py"],
    datas=[
        ("../frontend/dist", "wink/interface"),
        ("src/wink/wink.ico", "wink"),
        ("src/wink/news/technology.json", "wink/news"),
        *copy_metadata("wink"),
        *collect_data_files("trafilatura"),
        *collect_data_files("justext"),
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
