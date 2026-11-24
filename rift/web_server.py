"""Production entry point with hosting-supplied port and one execution worker."""
import os
import sys


def server_arguments(port):
    if not isinstance(port, str) or not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise ValueError('PORT must be an integer between 1 and 65535.')
    return ['gunicorn', '--bind', '0.0.0.0:' + str(int(port)), '--workers', '1',
            '--threads', '4', '--timeout', '60', 'rift.web_app:create_app()']


def main():
    try:
        args = server_arguments(os.environ.get('PORT', '8080'))
    except ValueError as error:
        sys.exit(str(error))
    os.execvp(args[0], args)


if __name__ == '__main__':
    main()
