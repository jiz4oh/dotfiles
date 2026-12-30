#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title Choose App and Copy Bundle ID
# @raycast.mode compact

# Optional parameters:
# @raycast.icon 🔍
# @raycast.packageName macOS Utilities

# Documentation:
# @raycast.description Choose an installed application and copy its Bundle ID

tmp_file=$(mktemp)
trap 'rm -f "$tmp_file"' EXIT

# Find installed applications from standard macOS application directories.
for dir in \
  "/Applications" \
  "/System/Applications" \
  "$HOME/Applications"
do
  if [ -d "$dir" ]; then
    find "$dir" \
      -type d \
      -name '*.app' \
      -prune \
      -print
  fi
done | sort -u > "$tmp_file"

if [ ! -s "$tmp_file" ]; then
  echo "No applications found"
  exit 1
fi

selected_path=$(
  osascript - "$tmp_file" <<'APPLESCRIPT'
on run argv
  set appFile to POSIX file (item 1 of argv)

  set appPaths to paragraphs of (read appFile as «class utf8»)

  set displayItems to {}

  repeat with appPath in appPaths
    if appPath is not "" then
      set appName to do shell script "/usr/bin/basename " & quoted form of appPath & " .app"
      set end of displayItems to appName & " — " & appPath
    end if
  end repeat

  set selectedItem to choose from list displayItems ¬
    with title "Select Application" ¬
    with prompt "Choose an application:" ¬
    OK button name "Copy Bundle ID" ¬
    cancel button name "Cancel"

  if selectedItem is false then
    return ""
  end if

  set selectedText to item 1 of selectedItem

  repeat with i from 1 to count displayItems
    if item i of displayItems is selectedText then
      return item i of appPaths
    end if
  end repeat

  return ""
end run
APPLESCRIPT
)

if [ -z "$selected_path" ]; then
  echo "Cancelled"
  exit 0
fi

bundle_id=$(
  mdls \
    -name kMDItemCFBundleIdentifier \
    -raw \
    "$selected_path"
)

if [ -z "$bundle_id" ] || [ "$bundle_id" = "(null)" ]; then
  echo "Unable to get Bundle ID"
  exit 1
fi

printf '%s' "$bundle_id" | pbcopy

echo "Copied: $bundle_id"
