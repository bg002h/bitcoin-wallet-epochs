#!/usr/bin/env python3
"""Build a phone-width measuring page for a Markdown file (lens l6).

Usage: python3 render_measure.py build <markdown> <github-markdown.css> <out.html>
       python3 render_measure.py report <dumped-dom.html>

build:  converts the Markdown with markdown-it-py (CommonMark + GFM tables),
        wraps it in the GitHub Markdown replica stylesheet inside a container
        whose width a script steps through a list of phone viewport widths,
        and records for every <pre> and <table> its clientWidth and
        scrollWidth (scrollWidth > clientWidth means sideways scrolling).
report: reads the DOM that headless Chromium dumped and prints the numbers.

What this does NOT cover: it is Chromium with this machine's fonts, not iOS
Safari with SF Mono / SF Pro, and the 16 px page gutter is an assumption about
github.com's mobile layout. It measures the same CSS rules (no-wrap <pre> with
overflow:auto; block table with max-width:100% and overflow:auto).
"""
import html
import json
import re
import sys

WIDTHS = [320, 375, 390, 393, 430]
GUTTER = 16

JS = r"""
(function () {
  var widths = %(widths)s;
  var phone = document.getElementById('phone');
  var out = {widths: widths, pre: [], table: [], advance: null, bodyFont: null};
  var probe = document.createElement('span');
  probe.textContent = new Array(101).join('M');
  var firstPre = document.querySelector('.markdown-body pre code') || document.querySelector('.markdown-body pre');
  firstPre.appendChild(probe);
  out.advance = probe.getBoundingClientRect().width / 100;
  out.preFont = getComputedStyle(firstPre).fontFamily + ' @ ' + getComputedStyle(firstPre).fontSize;
  firstPre.removeChild(probe);
  out.bodyFont = getComputedStyle(document.querySelector('.markdown-body')).fontFamily + ' @ ' +
                 getComputedStyle(document.querySelector('.markdown-body')).fontSize;
  var pres = document.querySelectorAll('.markdown-body pre');
  var tables = document.querySelectorAll('.markdown-body table');
  for (var i = 0; i < pres.length; i++) out.pre.push({first: pres[i].textContent.split('\n')[0].slice(0, 40), m: {}});
  for (var j = 0; j < tables.length; j++) out.table.push({first: tables[j].rows[0].textContent.replace(/\s+/g, ' ').trim().slice(0, 40), m: {}});
  widths.forEach(function (w) {
    phone.style.width = w + 'px';
    void phone.offsetWidth;
    for (var i = 0; i < pres.length; i++) {
      var p = pres[i];
      var cs = getComputedStyle(p);
      var inner = p.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
      out.pre[i].m[w] = {client: p.clientWidth, scroll: p.scrollWidth, inner: inner,
                         cols: Math.floor(inner / out.advance), over: p.scrollWidth - p.clientWidth};
    }
    for (var j = 0; j < tables.length; j++) {
      var t = tables[j];
      var tallest = 0, cols = [];
      for (var r = 0; r < t.rows.length; r++) tallest = Math.max(tallest, t.rows[r].getBoundingClientRect().height);
      for (var c = 0; c < t.rows[0].cells.length; c++) cols.push(Math.round(t.rows[0].cells[c].getBoundingClientRect().width));
      out.table[j].m[w] = {client: t.clientWidth, scroll: t.scrollWidth, over: t.scrollWidth - t.clientWidth,
                           height: Math.round(t.getBoundingClientRect().height), tallestRow: Math.round(tallest), cols: cols};
    }
  });
  document.getElementById('results').textContent = JSON.stringify(out);
})();
"""


def build(md_path, css_path, out_path):
    from markdown_it import MarkdownIt

    md = MarkdownIt("commonmark").enable("table")
    body = md.render(open(md_path, encoding="utf-8").read())
    css = open(css_path, encoding="utf-8").read()
    page = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<style>" + css + "</style>"
        "<style>body{margin:0}#phone{margin:0}"
        ".markdown-body{box-sizing:border-box;padding:%dpx}</style></head><body>"
        "<div id='phone'><article class='markdown-body'>" % GUTTER
        + body
        + "</article></div><pre id='results'></pre><script>"
        + JS % {"widths": json.dumps(WIDTHS)}
        + "</script></body></html>"
    )
    open(out_path, "w", encoding="utf-8").write(page)
    print("wrote", out_path, len(page), "bytes")


def report(dom_path):
    dom = open(dom_path, encoding="utf-8").read()
    m = re.search(r"<pre id=\"results\">(.*?)</pre>", dom, re.S)
    if not m or not m.group(1).strip():
        sys.exit("no results in dumped DOM")
    data = json.loads(html.unescape(m.group(1)))
    print("pre font:", data["preFont"])
    print("body font:", data["bodyFont"])
    print("monospace advance: %.3f px per character" % data["advance"])
    print("page gutter assumed: %d px each side" % GUTTER)
    print()
    for i, p in enumerate(data["pre"], 1):
        print("PRE %d first line: %r" % (i, re.sub(r"\S+@\S+", "<address elided>", p["first"])))
        for w in data["widths"]:
            v = p["m"][str(w)]
            state = "SCROLLS (cut off by %d px)" % v["over"] if v["over"] > 0 else "fits"
            print("   viewport %3d: text area %3d px = %2d columns; %s" % (w, v["inner"], v["cols"], state))
    print()
    for j, t in enumerate(data["table"], 1):
        print("TABLE %d header: %r" % (j, t["first"]))
        for w in data["widths"]:
            v = t["m"][str(w)]
            state = "SCROLLS (cut off by %d px)" % v["over"] if v["over"] > 0 else "fits"
            print("   viewport %3d: box %3d px, content %3d px; %s; height %4d px, tallest row %3d px; column widths %s"
                  % (w, v["client"], v["scroll"], state, v["height"], v["tallestRow"], v["cols"]))


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(*sys.argv[2:5])
    else:
        report(sys.argv[2])
