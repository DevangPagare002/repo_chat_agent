import os
import stat

def force_remove(func, path, exc_info):
    os.chmod(path, stat.S_IWRITE)
    func(path)
