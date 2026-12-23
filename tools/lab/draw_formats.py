"""Count Wine 10 Direct3D draw formats without retaining the trace."""

# Device 2 calls can lead to Device 3 and then Device 7 trace messages for
# the same request. Count only the final level for primitive submissions.
# Keep the message counts for other entry points separate. A previously
# unseen format or a missing format field cannot count as a known layout.
SUMMARY = r"""
function report(  key) {
    printf "Formats: scenes=%d draws=%d other=%d transforms=%d", scenes, draws, other, transforms
    for (key in counts) printf " %s=%d", key, counts[key]
    print ""
    fflush()
}
/:trace:loaddll:/ && /[Hh][Ww]_[Dd]3[Dd][.]|[Dd][Dd][Rr][Aa][Ww][.]/ {
    if (tolower($0) ~ /[ :]loaded .*hw_d3d[.]dll/) print "Module: hw_d3d.dll"
    if (tolower($0) ~ /[ :]loaded .*ddraw[.]dll/) print "Module: ddraw.dll"
    next
}
!/:trace:ddraw:d3d_device[1237]_/ { next }
/:d3d_device[1237]_(Set|Multiply)Transform / { ++transforms; next }
/:d3d_device[1237]_(Execute|Draw(Indexed)?Primitive(VB|Strided)) / { ++other; next }
/:d3d_device7_Draw(Indexed)?Primitive / {
    key = "unknown"
    if (match($0, / fvf 0x[[:xdigit:]]+,/)) {
        key = tolower(substr($0, RSTART + 5, RLENGTH - 6))
        if (length(key) > 10 || (!(key in counts) && length(counts) >= 16)) key = "unknown"
    }
    ++counts[key]
    ++draws
    next
}
/:d3d_device7_EndScene / {
    ++scenes
    if (scenes == 1 || scenes % 60 == 0) report()
}
END { report() }
"""

# The pipe ends inside the isolated desktop. No vertex data, raw diagnostics,
# handles, file paths or addresses are saved in this mode.
COMMAND = """trap 'rmdir /tmp/flight-active' EXIT
WINEDEBUG=-all,trace+loaddll,trace+ddraw wine ./space.exe 2>&1 | LC_ALL=C awk "$1" > /tmp/flight.log"""
