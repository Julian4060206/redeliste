set -eu
# Tailwind wertet die Klassen der Vorlagen aus. Im Betrieb ist kein CDN erforderlich.
node_modules/.bin/tailwindcss -i styles.css --content './templates/*.html' -o static/style.css --minify
# Die lokale Bibliothek und die Lizenztexte gemeinsam ausliefern.
cp node_modules/sortablejs/Sortable.min.js static/
cp node_modules/sortablejs/LICENSE static/Sortable.LICENSE
cp node_modules/tailwindcss/LICENSE static/Tailwind.LICENSE
