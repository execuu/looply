#!/usr/bin/env bash
# Verify an already-booted emulator against the exact APK delivered by the build.
set -euo pipefail
apk=${1:?Supply a universal APK}
evidence=${2:?Supply an evidence directory}
mkdir -p "$evidence"
aapt=$(find "${ANDROID_HOME:?}/build-tools" -mindepth 2 -maxdepth 2 -name aapt -type f | sort -V | tail -1)
test -x "$aapt"
"$aapt" dump badging "$apk" > "$evidence/android-package.txt"
package=$(sed -n "s/^package: name='\([^']*\)'.*/\1/p" "$evidence/android-package.txt")
test -n "$package"
adb shell wm size 1080x1920
adb shell wm density 420
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
adb shell getprop ro.build.fingerprint > "$evidence/android-device.txt"
adb install -r "$apk" | tee "$evidence/android-install.txt"
component=$(adb shell cmd package resolve-activity --brief -a android.intent.action.MAIN \
    -c android.intent.category.LAUNCHER "$package" | tr -d '\r' | tail -1)
[[ "$component" == "$package/"* ]]
adb shell am start -W -n "$component" | tee "$evidence/android-launch.txt"
grep -Fq 'Status: ok' "$evidence/android-launch.txt"

capture_screen() {
    local name=$1 pattern=$2
    local wait_x wait_y
    for attempt in {1..30}; do
        adb exec-out screencap -p > "$evidence/$name.png"
        tesseract "$evidence/$name.png" "$evidence/$name" --psm 11 2>/dev/null
        if grep -Eiq "$pattern" "$evidence/$name.txt"; then
            return 0
        fi
        # On a cold emulator the Android home screen can put its own dialog
        # over the launched activity. Only dismiss that specific launcher dialog.
        if grep -Eiq 'Quickstep (isn.t|is not) responding' "$evidence/$name.txt"; then
            read -r wait_x wait_y < <(
                tesseract "$evidence/$name.png" stdout --psm 11 tsv 2>/dev/null |
                    awk -F '\t' 'tolower($12) == "wait" {print int($7+$9/2), int($8+$10/2); exit}'
            ) || true
            if [[ "$wait_x $wait_y" =~ ^[0-9]+\ [0-9]+$ ]]; then
                adb shell input tap "$wait_x" "$wait_y"
                adb shell am start -W -n "$component" >/dev/null
            fi
        fi
        sleep 2
    done
    adb logcat -d -s flutter AndroidRuntime ActivityTaskManager > "$evidence/android-diagnostics.txt"
    echo "Expected app content was absent from $name." >&2
    return 1
}

capture_screen android-overview 'Return.*Reuse|CCS RECYCLING PROGRAM|academic incentives'
adb shell pidof "$package" > "$evidence/android-pid.txt"

# Locate the real navigation label on the screenshot. This checks a second rendered
# application screen, so an installed package or a static splash cannot pass.
tesseract "$evidence/android-overview.png" stdout --psm 11 tsv 2>/dev/null \
    > "$evidence/android-overview.tsv"
coords=$(awk -F '\t' 'tolower($12) == "collections" {print int($7+$9/2), int($8+$10/2); exit}' \
    "$evidence/android-overview.tsv")
if [[ -z "$coords" ]]; then
    # Android can display just the selected label. Its four equal-width destinations
    # put Collections at 3/8 of the display, on the same row as the visible Overview.
    coords=$(awk -F '\t' 'tolower($12) == "overview" && $8 > 1000 {print 405, int($8+$10/2); exit}' \
        "$evidence/android-overview.tsv")
fi
[[ "$coords" =~ ^[0-9]+\ [0-9]+$ ]]
read -r tap_x tap_y <<< "$coords"
adb shell input tap "$tap_x" "$tap_y"
capture_screen android-collections 'Bottle submissions|bottle hand-ins'
adb shell pidof "$package" > "$evidence/android-pid.txt"
