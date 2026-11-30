#!/bin/sh
set -eu

command -v curl >/dev/null || { echo 'Install curl.' >&2; exit 1; }
command -v pdftotext >/dev/null || { echo 'Install Poppler (pdftotext).' >&2; exit 1; }

cd "$(dirname "$0")"
mkdir -p downloads
tmp=$(mktemp -d downloads/.tmp.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

for name in TR-6S_Manual_eng02_W TR-6S_Parameter_eng04_W TR-6S_MIDIImpleChart_eng02_W; do
	pdf="downloads/$name.pdf"
	if [ -s "$pdf" ]; then
		pdftotext -layout "$pdf" "$tmp/$name.txt"
	else
		curl -fLsS --connect-timeout 15 --max-time 120 -o "$tmp/$name.pdf" \
			"https://static.roland.com/assets/media/pdf/$name.pdf"
		pdftotext -layout "$tmp/$name.pdf" "$tmp/$name.txt"
		mv "$tmp/$name.pdf" "$pdf"
	fi
	mv "$tmp/$name.txt" "downloads/$name.txt"
done
