"""Turn a GitHub GraphQL contribution calendar on stdin into a looping GIF."""
from collections import deque
import json
import sys

from PIL import Image, ImageDraw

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


pitch = 20
board = Image.new("P", (pitch * len(weeks) + 20, 160))
board.putpalette(bytes.fromhex("0d1526 20304a 244d94 306ee4 599fff 98daff 377cff 51aaff 75dfff a4faff ffffff"))


def tile(draw, pos, color, inset=2):
    x, y = (10 + pitch * n for n in pos)
    draw.rounded_rectangle((x+inset, y+inset, x+19-inset, y+19-inset), 5, fill=color)


pen = ImageDraw.Draw(board)
for pos, level in cells.items():
    tile(pen, pos, level)
frames = [board.copy()]
for body in chase():
    if body:
        tile(pen, body[-1], 1)
    frame = board.copy()
    for i, pos in enumerate(reversed(body)):
        tile(ImageDraw.Draw(frame), pos, 10-i, 1)
    frames.append(frame)
frames[0].save("assets/snake.gif", save_all=True, append_images=frames[1:],
               duration=[1600] + [70] * (len(frames)-2) + [500], loop=0, optimize=False)
