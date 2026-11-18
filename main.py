import sys
from generator import generate_system
from formatter import format_system
from output import print_system, save_system

# Print as UTF-8 even when output is redirected (Windows would otherwise use
# cp1252 and crash on symbols like the arrow or superscripts).
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

key = "Alyssa!"

system    = generate_system(key)
formatted = format_system(system)

print_system(system)
save_system(system, formatted)
