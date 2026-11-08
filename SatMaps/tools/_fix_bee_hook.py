from pathlib import Path
app = Path("ui/js/app.js")
txt = app.read_text(encoding="utf-8")

# Fix leading # comments that are invalid JS (convert block header # lines to //)
# Only the ones we introduced at the beeswarm block start
bad = """}
# §6.2 Record outcome beeswarm + calendar rail + family multiples
# Visual only; uses trackRecord entries' stored fwd returns as the beeswarm R-axis.
# True stop-distance R-multiples are NOT in the record — labelled honestly.

function trBeeReducedMotion"""
# Encoding may have mangled — and §; find by unique function name
idx = txt.find("function trBeeReducedMotion")
if idx < 0:
    raise SystemExit("trBeeReducedMotion missing")
# Walk back to find the `}` of renderTrackRecord
chunk = txt[idx-400:idx]
print("BEFORE trBee:", repr(chunk[-200:]))

# Replace any line-start # comments between renderTrackRecord end and trBeeReducedMotion
start = txt.rfind("\n}", 0, idx)
# from start to idx, convert lines starting with # to //
region = txt[start:idx]
fixed_lines = []
for line in region.splitlines(True):
    if line.lstrip().startswith("#"):
        # preserve indent
        lead = line[:len(line)-len(line.lstrip())]
        fixed_lines.append(lead + "//" + line.lstrip()[1:])
    else:
        fixed_lines.append(line)
txt = txt[:start] + "".join(fixed_lines) + txt[idx:]

# Insert call before closing brace of renderTrackRecord
# Find FLAGS block again
flag = 'cap.textContent = "FLAGS: every row on this day'
fi = txt.find(flag)
if fi < 0:
    raise SystemExit("FLAGS missing")
# Find the function close: after flags, pattern of closing braces then blank then // or function trBee
marker = "function trBeeReducedMotion"
mi = txt.find(marker)
# Between fi and mi should be the end of renderTrackRecord
between = txt[fi:mi]
print("BETWEEN len", len(between))
print(repr(between[-120:]))

if "paintTrackOutcomeViz(doc, meta, state, shown)" not in txt[fi:mi]:
    # Replace the last standalone `}\n` before trBee with call+close
    # Structure ends with:      }\n    }\n  }\n}\n\n//...\n\nfunction trBee
    close = """      }
    }
  }
}
"""
    # Find last occurrence of this exact close before trBee
    ci = txt.rfind("""        } else if (cap) {
          cap.remove();
        }
      }
    }
  }
}
""", 0, mi)
    if ci < 0:
        raise SystemExit("close block not found for hook")
    old = """        } else if (cap) {
          cap.remove();
        }
      }
    }
  }
}
"""
    new = """        } else if (cap) {
          cap.remove();
        }
      }
    }
  }
  // §6.2 Record outcome beeswarm + calendar rail + family multiples (visual only)
  try { paintTrackOutcomeViz(doc, meta, state, shown); } catch (err) { try { console.warn("tr-bee", err); } catch (_) {} }
}
"""
    txt = txt[:ci] + new + txt[ci+len(old):]
    print("hooked call")
else:
    print("call already in renderTrackRecord region")

app.write_text(txt, encoding="utf-8")
# verify
t2 = app.read_text(encoding="utf-8")
assert "paintTrackOutcomeViz(doc, meta, state, shown)" in t2
# no raw # comment lines immediately before trBee
pre = t2[t2.find("function trBeeReducedMotion")-300:t2.find("function trBeeReducedMotion")]
for line in pre.splitlines():
    if line.lstrip().startswith("#"):
        raise SystemExit("still has # comment: " + line)
print("OK, # comments fixed, call present")
print("call lines:")
for i,line in enumerate(t2.splitlines(),1):
    if "paintTrackOutcomeViz(doc" in line:
        print(i, line.strip())
