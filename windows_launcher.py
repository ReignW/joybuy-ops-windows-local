import multiprocessing
import sys

import server


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.argv = ["Joybuy Ops"]
    server.main()
