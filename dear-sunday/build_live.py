"""Build the live Dear Sunday site into _site/.

index.html is written as a Claude preview page, which the preview adds the
<html>, <head> and <body> wrapper to. This copies every file and gives
index.html that wrapper so it works on any normal web host."""
import pathlib, shutil, sys

src = pathlib.Path(__file__).parent
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
for f in src.iterdir():
    if f.is_file() and f.suffix != ".py":
        shutil.copy2(f, out / f.name)

page = (src / "index.html").read_text(encoding="utf-8")
if "<html" not in page.lower():
    head, sep, body = page.partition("<header>")
    if not sep:
        sys.exit("index.html: could not find <header>")
    page = ('<!doctype html>\n<html lang="en">\n<head>\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
            + head.rstrip() + "\n</head>\n<body>\n" + sep + body.rstrip() + "\n</body>\n</html>\n")
(out / "index.html").write_text(page, encoding="utf-8")
print("built", len(list(out.iterdir())), "files into", out)
