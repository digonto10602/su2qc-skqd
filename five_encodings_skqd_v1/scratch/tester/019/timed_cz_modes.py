import sys,os; sys.path.insert(0,"src")
import fenc
from fenc.timed_cz import timed_cz
class Bomb:
    def __reduce__(self): return (os._exit,(3,))
if __name__=="__main__":
    print("None circuit (worker raises):", timed_cz(None,7,60)[:2])
    try: print(timed_cz(Bomb(),7,60)[:2])
    except BaseException as e: print("child dies without a message ->", type(e).__name__, e)
