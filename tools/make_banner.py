#!/usr/bin/env python3
"""Banner for a repository README (1200x300, animated SVG) or its social preview (1280x640, static SVG to render
as PNG), in the portfolio's theme: near-black, amber-to-blue gradient, a small network motif.

  python3 tools/make_banner.py NAME "Tagline" "chip 1" "chip 2" ... > assets/banner.svg
  python3 tools/make_banner.py --social NAME "Tagline" "chip 1" ... > social.svg
"""
import html, sys

social = sys.argv[1] == "--social"
args = sys.argv[2:] if social else sys.argv[1:]
name, tagline, chips = args[0], args[1], args[2:]
W, H = (1280, 640) if social else (1200, 300)
e = html.escape

# chips laid out left to right
chip_svg, x = [], 0
for c in chips:
    w = int(len(c) * (10.6 if social else 8.4)) + (44 if social else 34)
    chip_svg.append(f'<g transform="translate({x},0)"><rect width="{w}" height="{40 if social else 34}" rx="{20 if social else 17}" '
                    f'fill="#1b1b1b" stroke="url(#edge)" stroke-width="2"/><text x="{w / 2}" y="{27 if social else 23}" '
                    f'text-anchor="middle" class="chip">{e(c)}</text></g>')
    x += w + 12

nodes = ([(970, 110), (1090, 80), (1180, 170), (1040, 230), (1150, 290)] if not social else
         [(980, 200), (1120, 150), (1220, 270), (1060, 360), (1190, 440)])
edges = [(0, 1), (1, 2), (0, 3), (3, 2), (3, 4), (1, 3)]
if not social:
    nodes = [(nx - 40, ny - 20) for nx, ny in nodes]
route = "M" + " L".join(f"{nodes[i][0]} {nodes[i][1]}" for i in (0, 1, 2, 3, 4))
back = "M" + " L".join(f"{nodes[i][0]} {nodes[i][1]}" for i in (4, 3, 0, 1, 2))
anim = "" if social else """
      .pkt { animation: travel 3.4s linear infinite; } .pkt2 { animation: travel 3.4s linear infinite 1.7s; }
      @keyframes travel { from { offset-distance: 0%; } to { offset-distance: 100%; } }
      .node { animation: pulse 3s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
      .n2 { animation-delay: .6s; } .n3 { animation-delay: 1.2s; } .n4 { animation-delay: 1.8s; } .n5 { animation-delay: 2.4s; }
      @keyframes pulse { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.3); } }
      @media (prefers-reduced-motion: reduce) { .pkt, .pkt2, .node { animation: none; } }"""
ny_name, ny_tag, ny_chips = (300, 372, 440) if social else (130, 182, 222)
size_name, size_tag = (88, 34) if social else (60, 24)
out = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{e(name)}: {e(tagline)}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#16120f"/><stop offset="1" stop-color="#0d141a"/></linearGradient>
    <linearGradient id="brand" x1="0" x2="1"><stop offset="0" stop-color="#e0a85a"/><stop offset="1" stop-color="#5fb7dc"/></linearGradient>
    <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="#553528"/><stop offset="1" stop-color="#025579"/></linearGradient>
    <radialGradient id="ga" cx="0.12" cy="0.15" r="0.6"><stop offset="0" stop-color="#553528" stop-opacity=".55"/><stop offset="1" stop-color="#553528" stop-opacity="0"/></radialGradient>
    <radialGradient id="gb" cx="0.92" cy="0.9" r="0.6"><stop offset="0" stop-color="#025579" stop-opacity=".55"/><stop offset="1" stop-color="#025579" stop-opacity="0"/></radialGradient>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="{0 if social else 22}"/></clipPath>
    <style>
      .name {{ font: 700 {size_name}px 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; }}
      .tag  {{ font: 500 {size_tag}px 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; fill: #d9d9d9; }}
      .chip {{ font: 600 {17 if social else 14}px 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; fill: #f0f0f0; }}
      .who  {{ font: 600 18px 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; fill: #9a9a9a; letter-spacing: 1px; }}{anim}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#ga)"/><rect width="{W}" height="{H}" fill="url(#gb)"/>
    <g fill="none" stroke="url(#edge)" stroke-width="2.5" opacity=".9">
      {''.join(f'<path d="M{nodes[a][0]} {nodes[a][1]} L{nodes[b][0]} {nodes[b][1]}"/>' for a, b in edges)}
    </g>
    {'' if social else f'<circle r="5" fill="#e0a85a" class="pkt" style="offset-path: path({chr(39)}{route}{chr(39)});"/><circle r="5" fill="#5fb7dc" class="pkt2" style="offset-path: path({chr(39)}{back}{chr(39)});"/>'}
    <g fill="#1b1b1b" stroke-width="3">
      {''.join(f'<circle class="node n{i + 1}" cx="{nx}" cy="{ny}" r="{14 if social else 11}" stroke="{"#e0a85a" if i % 2 == 0 else "#5fb7dc"}"/>' for i, (nx, ny) in enumerate(nodes))}
    </g>
    {f'<text x="70" y="120" class="who">HUMOROUSWARRIOR / {e(name).upper()}</text>' if social else ''}
    <text x="{68 if social else 56}" y="{ny_name}" class="name" fill="url(#brand)">{e(name)}</text>
    <text x="{70 if social else 58}" y="{ny_tag}" class="tag">{e(tagline)}</text>
    <g transform="translate({70 if social else 58},{ny_chips})">{''.join(chip_svg)}</g>
  </g>
</svg>
'''
sys.stdout.write(out)
