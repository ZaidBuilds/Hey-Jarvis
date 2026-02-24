import multiprocessing
import os
import sys

# To run Jarvis
def startJarvis():
        # Code for process 1
        print("Process 1 (UI) is running.")
        from main import start
        start()

# To run hotword
def listenHotword():
        # Code for process 2
        print("Process 2 (Hotword) is running.")
        from engine.features import hotword
        hotword()

if __name__ == '__main__':
        # On Windows, freeze_support is needed for multiprocessing with executables (e.g. PyInstaller)
        multiprocessing.freeze_support()

        p1 = multiprocessing.Process(target=startJarvis)
        p2 = multiprocessing.Process(target=listenHotword)
        p1.start()
        p2.start()

        try:
            p1.join()
        except KeyboardInterrupt:
            pass
        finally:
            if p2.is_alive():
                p2.terminate()
                p2.join()

            print("Jarvis system stopped.")
