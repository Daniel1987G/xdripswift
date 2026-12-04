"""Create black app icons from reviewed upstream artwork; no app logic changes."""
from pathlib import Path
import hashlib
import io
import json
from PIL import Image

ICONS = {
    "xDrip Watch App/Assets.xcassets/AppIcon.appiconset/Icon-1025.png": "2d1aa91b153eff176d949f5826c0bcdc32d7be96",
    "xDrip Watch Complication/Assets.xcassets/AppIcon.appiconset/Icon-1025.png": "2d1aa91b153eff176d949f5826c0bcdc32d7be96",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-1025.png": "2d1aa91b153eff176d949f5826c0bcdc32d7be96",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-121.png": "425064bf18e68cb9b094d9fa07bb23d0124283bf",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-122.png": "425064bf18e68cb9b094d9fa07bb23d0124283bf",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-153.png": "529c3fd8303f2e8abd43ac00a7fba9de0f96178e",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-168.png": "5429bb6d90007c68a3288c65aaf21b5a1be5869d",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-181.png": "9d8d7d0e6676495410f89d33d63e7c07217243f8",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-21.png": "758800a3c17aadae8b1c8419c2531eddc81212a3",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-30.png": "305762a2c6b174433e3cb83e2d71126a9ca6ee43",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-41.png": "96f7a418a24f26fad2392c2451b38a6cef22a00f",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-42.png": "96f7a418a24f26fad2392c2451b38a6cef22a00f",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-43.png": "96f7a418a24f26fad2392c2451b38a6cef22a00f",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-59.png": "78a8c05c4cc80af56e732ab0852817b655858c49",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-61.png": "4899f3045e7605cc9e4d7a0399d30b693d966ab0",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-62.png": "78a8c05c4cc80af56e732ab0852817b655858c49",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-77.png": "05c927393c8a12eaa0c68aad553e538f94d0fa51",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-81.png": "cb178471f77f2c1f8fd68c9053dde53ecdbc3a35",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-82.png": "cb178471f77f2c1f8fd68c9053dde53ecdbc3a35",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-89.png": "4fa35206d99c0c3def621e58cf595e0169c2e50f",
    "xDrip/Resources/Assets.xcassets/AppIconPreview.imageset/AppIconPreview@2x.png": "425064bf18e68cb9b094d9fa07bb23d0124283bf",
    "xDrip/Resources/Assets.xcassets/AppIconPreview.imageset/AppIconPreview@3x.png": "9d8d7d0e6676495410f89d33d63e7c07217243f8"
}
MANIFESTS = {
    "xDrip Watch App/Assets.xcassets/AppIcon.appiconset/Contents.json": "0c22f513140823661a668509be6e217f362bdf90",
    "xDrip Watch Complication/Assets.xcassets/AppIcon.appiconset/Contents.json": "0c22f513140823661a668509be6e217f362bdf90",
    "xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Contents.json": "23493e8a119baafc66d545ff64184f4d1d3816e7",
    "xDrip/Resources/Assets.xcassets/AppIconPreview.imageset/Contents.json": "d433892b5b7e8616ce4d1466218267e7445f7bfa"
}
SOURCE = Path("xDrip/Resources/Assets.xcassets/AppIcon.appiconset/Icon-1025.png")

def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

def verified(path, sha):
    data = Path(path).read_bytes()
    if blob_sha(data) != sha:
        raise SystemExit(f"Upstream icon changed: {path}. Review required before building.")
    return data

def black_artwork(image):
    rgb = image.convert("RGB")
    if rgb.size != (1024, 1024):
        raise SystemExit("Unexpected source icon size")
    # The original is a white logo on a blue gradient. Estimate the red
    # background level from both outside edges; recover white coverage.
    # A small tolerance removes residual blue-background rounding noise.
    red = rgb.getchannel("R")
    w, h = red.size
    out = Image.new("L", red.size)
    pixels = red.load()
    result = out.load()
    for y in range(h):
        left = pixels[0, y]
        right = pixels[w-1, y]
        for x in range(w):
            base = left + (right-left)*x/(w-1) + 5
            base = min(base, 254)
            result[x,y] = max(0, min(255, round(255*(pixels[x,y]-base)/(255-base))))
    if out.getextrema() != (0, 255):
        raise SystemExit("Unexpected icon contrast")
    # Make the logo white and the background true black; preserve smooth edges.
    return out.convert("RGB")

def main():
    for path, sha in MANIFESTS.items():
        data = verified(path, sha)
        directory = Path(path).parent
        names = {i["filename"] for i in json.loads(data)["images"] if "filename" in i}
        expected = {Path(p).name for p in ICONS if Path(p).parent == directory}
        if names != expected or {p.name for p in directory.glob("*.png")} != expected:
            raise SystemExit(f"Unexpected icon catalog structure: {directory}")
    originals = {Path(path): verified(path, sha) for path, sha in ICONS.items()}
    with Image.open(io.BytesIO(originals[SOURCE])) as im:
        artwork = black_artwork(im)
    output = {}
    for path, data in originals.items():
        with Image.open(io.BytesIO(data)) as original:
            image = artwork.resize(original.size, Image.Resampling.LANCZOS)
            if image.mode != "RGB" or image.size != original.size:
                raise SystemExit(f"Unexpected output: {path}")
            buffer = io.BytesIO()
            image.save(buffer, format="PNG", optimize=True)
            output[path] = buffer.getvalue()
    for path, data in output.items():
        path.write_bytes(data)
        print(f"Black icon: {path}")
    print(f"Updated {len(output)} icon files; no other project files changed.")

if __name__ == "__main__":
    main()
