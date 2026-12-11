"""Station glyphs and scrolling fabric for the Create schedule surface."""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, PngImagePlugin


STATIONS = Path(__file__).parent / "art" / "trade_stations.png"


def outlined_station(face):
    content = Image.new("RGBA", (face.width+4, face.height+4))
    content.paste(face, (2, 2))
    shape = Image.new("L", content.size)
    shape.putdata([255 if a == 255 or (a and (r or g or b)) else 0 for r,g,b,a in content.getdata()])
    content.putalpha(shape)
    def expand(mask):
        result = mask.copy()
        for x,y in ((0,1),(0,-1),(-1,0),(1,0)):
            layer = Image.new("L", mask.size)
            layer.paste(mask, (x,y))
            result = ImageChops.lighter(result, layer)
        return result
    white = expand(shape)
    edge = expand(white)
    result = Image.new("RGBA", (content.width, content.height+2))
    result.paste((8,9,11,173), (0,2,content.width,content.height+2), edge)
    result.paste((9,9,9,255), (0,0,*content.size), edge)
    result.paste((255,255,255,255), (0,0,*content.size), white)
    result.alpha_composite(content)
    return result


def add_flight_art(export, namespace):
    atlas = Image.new("RGBA", (256, 256))
    with Image.open(STATIONS) as stations:
        for source_y, size, target_y in [(0,18,0), (20,11,27)]:
            for x,target_x in [(0,0),(20,25)]:
                face = stations.crop((x,source_y,x+size,source_y+size))
                atlas.paste(outlined_station(face), (target_x,target_y))

    draw = ImageDraw.Draw(atlas)
    for side, y in ((18, 0), (11, 27)):
        draw.rectangle((50, y+2, 49 + side, y+side+1), fill=(8,9,11,173))
        draw.rectangle((50, y, 49 + side, y + side - 1), fill="#100f10")
        draw.rectangle((51, y + 1, 48 + side, y + side - 2), fill="#ffffff")

    # Same three-pixel material in the four travel directions. Successive
    # samples underneath the stationary edge give the track a continuous crawl.
    palette = (("#bac0bb", "#a1a8a4", "#aeb4b0"), ("#acb2af", "#7c8584", "#8e9795"),
               ("#969e9c", "#707978", "#828b89"))
    for along in range(256):
        for depth, (face, seam, bevel) in enumerate(palette):
            phase = (along - depth) % 8
            color = seam if phase == 0 else bevel if phase == 1 else face
            if along < 128:
                draw.point((along, 64 + depth), fill=color)
                draw.point((127 - along, 69 - depth), fill=color)
            draw.point((242 - depth, along), fill=color)
            draw.point((245 + depth, 255 - along), fill=color)

    notice = PngImagePlugin.PngInfo()
    notice.add_text("Source", "Colour adaptations of house.png and basket.png from webbukkit/dynmap, "
                    "93b454efb8802dc7406d6873434f2aeec5c636f4, DynmapCore/src/main/resources/markers.")
    notice.add_text("License", STATIONS.with_name("LICENSE").read_text(encoding="utf-8"), zip=True)
    export.png(namespace, "gui/works/dispatch_board", atlas, pnginfo=notice)
