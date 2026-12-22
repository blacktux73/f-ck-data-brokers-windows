import json
import os
import sys

from fuck_data_brokers import main


def dump_commands():
    """Describe every command and option as JSON, so a GUI can build its forms from the CLI itself."""
    from fuck_data_brokers import cli
    out = []
    for name, text, takes in cli.COMMANDS:
        args = []
        for flag, o in takes:
            args.append({
                'flag': flag,
                'positional': not flag.startswith('-'),
                'dest': o.get('dest'),
                'type': getattr(o.get('type'), '__name__', None),
                'choices': o.get('choices'),
                'nargs': o.get('nargs'),
                'action': o.get('action'),
                'default': None if os.path.isabs(str(o.get('default'))) else o.get('default'),  # a build-machine path must not ship
                'metavar': o.get('metavar'),
                'help': o.get('help', ''),
            })
        out.append({'name': name, 'help': text, 'args': args})
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == '--dump-commands':
        dump_commands()
        sys.exit(0)
    sys.exit(main() or 0)
