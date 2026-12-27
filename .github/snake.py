"""Turn a GitHub GraphQL contribution calendar on stdin into a looping GIF."""
from collections import deque
import json
import sys

from datetime import date

from PIL import Image, ImageDraw, ImageFont

weeks = json.load(sys.stdin)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
cells = {(x, day["weekday"]): levels.index(day["contributionLevel"])
         for x, week in enumerate(weeks) for day in week["contributionDays"]}
if len(cells) < 350 or not any(cells.values()):
    raise ValueError("Missing contribution history")


def chase():
    """Take the shortest path to the nearest remaining contribution."""
    body = deque(maxlen=5)
    head = (0, 3)
    while any(cells.values()):
        queue = deque([(head, [])])
        seen = set(body)
        while queue:
            pos, path = queue.popleft()
            if cells.get(pos):
                break
            x, y = pos
            for step in [(x+1, y), (x, y-1), (x, y+1), (x-1, y)]:
                if step in cells and step not in seen:
                    seen.add(step)
                    queue.append((step, path + [step]))
        else:
            # Shorten the tail if it has boxed in the head.
            body.popleft()
            continue
        for head in path or [head]:
            cells[head] = 0
            body.append(head)
            yield list(body)
    while body:
        body.popleft()
        yield list(body)


pitch = 26
width = 74 + pitch * len(weeks)
font = ImageFont.load_default(size=23)
history = cells.copy()
route = list(chase())


def tile(draw, pos, color):
    x, y = pos
    left, top = 66 + pitch*x, 40 + pitch*y
    draw.rounded_rectangle((left, top, left+19, top+19), 4, fill=color)


def render(suffix, palette):
    board = Image.new("P", (width, 272))
    board.putpalette(bytes.fromhex(palette))
    pen = ImageDraw.Draw(board)

    def label(x, y, text):
        pen.text((x, y), text, fill=11, font=font)

    last_month = None
    for x, week in enumerate(weeks):
        month = date.fromisoformat(week["contributionDays"][0]["date"]).strftime("%b")
        if month != last_month and x < len(weeks)-1:
            if x == 0 and len(weeks) > 2 and week["contributionDays"][0]["date"][8:] > "20":
                continue
            label(66 + x*pitch, 4, month)
            last_month = month
    for y, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        label(0, 36 + y*pitch, name)
    for pos, level in history.items():
        tile(pen, pos, level + 1)
    label(width-264, 233, "Less")
    for index in range(5):
        left = width-201 + index*pitch
        pen.rounded_rectangle((left, 237, left+19, 256), 4, fill=index+1)
    label(width-65, 233, "More")
    base = f"assets/snake{suffix}"
    board.save(base + ".png")
    frames = [board.copy()]
    for body in route:
        if body:
            tile(pen, body[-1], 1)
        frame = board.copy()
        for i, pos in enumerate(reversed(body)):
            tile(ImageDraw.Draw(frame), pos, 10-i)
        frames.append(frame)
    frames[0].save(base + ".gif", save_all=True, append_images=frames[1:],
                   duration=[1800] + [80] * (len(frames)-2) + [500], loop=0, optimize=False)


render("", "ffffff eff2f5 aceebb 4ac26b 2da44e 116329 45c76c 239843 167137 104728 15251a 24292f")
render("-dark", "0d1117 21262d 033a16 196c2e 2ea043 56d364 239641 47c958 73e684 a2f9ac f0fff4 e6edf3")
