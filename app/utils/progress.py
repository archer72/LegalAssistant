try:
    from tqdm import tqdm
except ImportError:
    # Offline fallback if tqdm is not installed
    def tqdm(iterable, desc=None):
        print(f"{desc}...")
        for item in iterable:
            yield item
