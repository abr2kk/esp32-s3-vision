"""Run a temporary acceptance test over raw REPL on the S3 Vision board."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from link import Link, ports

def main():
    link = Link(sys.argv[1] if sys.argv[1] != 'usb' else ports()[0])
    try:
        print(link.connect(), flush=True)
        for name in sys.argv[2:]:
            link.reset()
            link.start(Path(name).read_text(encoding='utf8'))
            print(link.read_to(b'\x04', 420).decode('utf8','replace'), flush=True)
            err = link.read_to(b'\x04>', 5)
            if err:
                raise RuntimeError(err.decode('utf8','replace'))
        link.s.write(b'\x02')
    finally:
        link.close()

if __name__ == '__main__':
    main()
