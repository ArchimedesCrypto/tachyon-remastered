"""Opt-in rollback checks in a throwaway lab image. No game, networking or mounts."""

from tools.lab import revisions, session

HARNESS = (
    r"""
mkdir /tmp/flight-active
touch LabShape.kite LabArt.enabled OpenGLid.ini
for name in Glide2x.dll LabArt.pack LabShape.pack LabWorld6.pack; do
    echo old > "$name"
done
echo pilot > untouched.sav
check="$1"
shift
if test "$check" = link; then ln -s untouched.sav LabWorld1.pack; fi
# Force one publication failure after both an upgrade and a fresh file.
set +e
(
set -e
trap 'rmdir /tmp/flight-active' EXIT
"""
    + revisions.UPDATE.replace(
        '    mv -T "$stage/$name" "$name"',
        '    if test "$check" = fail && test "$name" = LabWorld6.pack; then exit 42; fi\n'
        '    mv -T "$stage/$name" "$name"',
    )
    + r"""
)
outcome=$?
set -e
test "$(cat untouched.sav)" = pilot
test ! -e /tmp/flight-active
test -z "$(find . -maxdepth 1 -name 'visuals.*' -print)"
shift 3
if test "$check" = update; then
    test "$outcome" = 0
    for file do test "$(cat "$file")" = "new $file"; done
else
    test "$outcome" != 0
    if test "$check" = fail; then test "$outcome" = 42; fi
    for file do
        case "$file" in
            Glide2x.dll|LabArt.pack|LabShape.pack|LabWorld6.pack) test "$(cat "$file")" = old ;;
            LabWorld1.pack) if test "$check" = link; then test -L "$file"; else test ! -e "$file"; fi ;;
            *) test ! -e "$file" ;;
        esac
    done
fi
echo "Passed $check"
"""
)


def main():
    docker = session.local_docker()
    payload, digest = revisions.bundle((name, f"new {name}".encode()) for name in revisions.FILES)
    for mode in ("update", "corrupt", "link", "fail"):
        cmd = [
            *docker,
            "run",
            "--rm",
            "-i",
            "--network=none",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--user=pilot",
            session.IMAGE,
            "sh",
            "-ec",
            HARNESS,
            "trial",
            mode,
            "resume",
            "",
            digest,
            *revisions.FILES,
        ]
        print(session.call(cmd, input_data=payload[:-30] if mode == "corrupt" else payload).strip())


if __name__ == "__main__":
    main()
