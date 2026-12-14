"""Serve the two-loop board from its Markdown table, on this Mac only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import urlsplit
import re

HERE = Path(__file__).resolve().parent
ADDRESS = ("127.0.0.1", 8358)


def read_board(source):
    board = {"loops": []}
    section = None
    for line in source.splitlines():
        if line.startswith("**首板**"):
            board["title"] = line[6:].strip()
        elif line.startswith("**更新**"):
            board["date"] = line[6:].strip()
        elif line.startswith("**需你确认**"):
            board["question"] = line[8:].strip()
        elif line.startswith("## "):
            section = {"name": line.split("·")[-1].strip(), "steps": []}
            board["loops"].append(section)
        elif line.lstrip().startswith("- "):
            item = re.fullmatch(r" *- (@?)([1-9]\d*\.[1-9]\d*(?:\.[1-9]\d*)?) (\S+) (.+)",line)
            if section is None or not item:
                raise ValueError("invalid task")
            marker,number,status,name=item.groups()
            name,_,criteria=name.partition(" ｜ ")
            if not name or not criteria:
                raise ValueError("missing acceptance sentence")
            indices=list(map(int,number.split(".")))
            if indices[0]>len(section["steps"]):
                raise ValueError("unknown stage")
            stage=section["steps"][indices[0]-1]
            tasks=stage["tasks"]
            if len(indices)==3:
                if not tasks or tasks[-1]["number"]!=number.rsplit(".",1)[0]:
                    raise ValueError("missing task parent")
                tasks=tasks[-1]["children"]
            if indices[-1]!=len(tasks)+1 or (marker and not stage["current"]):
                raise ValueError("task order or focus")
            tasks.append(dict(number=number,name=name,status=status,criteria=criteria,current=bool(marker),children=[]))
        elif line.startswith("|") and not line.startswith(("|步骤|", "|---")):
            cells = [re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", c.strip())
                     for c in line.strip("|").split("|")]
            if section is None or len(cells) != 7 or not all(cells):
                raise ValueError("invalid step")
            name, status, progress, need, action, output, criteria = cells
            section["steps"].append(dict(name=name.lstrip("★ ").strip(), status=status,
                progress=progress, need=need, action=action, output=output, criteria=criteria,
                current=name.startswith("★"),tasks=[]))
    loops = board["loops"]
    if (not board.get("question") or not board.get("title") or not board.get("date") or len(loops) != 2
            or not all(loop["steps"] for loop in loops)
            or len(loops[0]["steps"]) != len(loops[1]["steps"])
            or sum(s["current"] for loop in loops for s in loop["steps"]) != 1
            or any(s["current"] and s["status"] == "已完成" for loop in loops for s in loop["steps"])):
        raise ValueError("missing board data or ambiguous current step")
    focus=[]
    for loop in loops:
        for stage in loop["steps"]:
            if not stage["tasks"]: raise ValueError("stage without tasks")
            for parent in stage["tasks"]:
                if parent["children"] and (parent["current"] or parent["status"]=="进行中"):
                    raise ValueError("only a leaf can run")
                for leaf in parent["children"] or [parent]:
                    if leaf["current"]: focus.append((stage,leaf))
                    if (leaf["status"]=="进行中" and not leaf["current"]) or (
                        leaf["status"]!="已完成" and "已完成" in (parent["status"],stage["status"])):
                        raise ValueError("inconsistent completion")
    if len(focus)!=1 or focus[0][1]["status"]=="已完成" or (
            (focus[0][0]["status"]=="进行中")!=(focus[0][1]["status"]=="进行中")):
        raise ValueError("invalid leaf focus")
    return board


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != "%s:%d" % ADDRESS:
            self.send_error(403)
            return
        if not self.path.startswith("/") or "#" in self.path:
            self.send_error(404)
            return
        url = urlsplit(self.path)
        if self.path in ("/rk3588", "/rk3588/tasks", "/rk3588/digital") or (url.path == "/" and url.query in ("", "view=live")):
            data = (HERE / "index.html").read_bytes()
            kind = "text/html"
        elif self.path in ("/rk3588/analysis", "/rk3588/return"):
            data = (HERE / "analysis.html").read_bytes()
            kind = "text/html"
        elif self.path == "/rk3588/return.png":
            try:
                data = (HERE.parent / "boards" / "rk3588-return.png").read_bytes()
            except OSError:
                self.send_error(404)
                return
            kind = "image/png"
        elif self.path == "/state":
            try:
                board = read_board((HERE.parent / "看板.md").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self.send_error(503, "Board unavailable")
                return
            data = json.dumps(board, ensure_ascii=False).encode()
            kind = "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind if kind == "image/png" else kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; img-src 'self' data:; connect-src 'self'; "
                         "style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(ADDRESS, Handler).serve_forever()
