import gc


class Image:
    def __init__(self, path: str, frame_time: int):
        self.path = path
        self.bytearr = None
        self.frame_time = frame_time

    def load(self) -> bytearray:
        if (self.bytearr is not None) and len(self.bytearr) > 0:
            return self.bytearr
        
        with open(self.path, "rb") as f:
            self.bytearr = bytearray(f.read())
            return self.bytearr
        
    def unload(self):
        self.bytearr = None

class GifImage(Image):
    def __init__(self, path: str, frame_count: int, frame_delay: int):
        super().__init__(path, frame_delay)
        self.frames = []
        self.frame_count = frame_count
        self.frame_delay = frame_delay

    def load(self) -> list[bytearray]:
        if len(self.frames) > 0:
            return self.frames
        
        with open(self.path, "rb") as f:
            for _ in range(self.frame_count):
                frame_data = bytearray(f.read(64 * 64 * 3))
                self.frames.append(frame_data)
        
        return self.frames
    
    def unload(self):
        # GC should deal with this
        self.frames = []


class Slideshow:
    def __init__(self, jsonData: list[dict]):
        self.images = []
        self.counter = -1
        for item in jsonData:
            if item["type"] == "image":
                self.images.append(Image(f"binaries/{item['file']}.bin", item["frame_time"]))
            elif item["type"] == "gif":
                self.images.append(GifImage(f"binaries/{item['file']}.bin", item["frame_count"], item["frame_delay"]))\
    
    def _fetch_next(self) -> Image | GifImage:
        self.counter = (self.counter + 1) % len(self.images)
        gc.collect()
        return self.images[self.counter]
    
    def _cache_next(self):
        self.images[(self.counter + 1) % len(self.images)].load()
    
    def _unload_last(self):
        if ((self.counter + 1) % len(self.images)) != self.counter:
            self.images[self.counter].unload()

    def next(self) -> Image | GifImage:
        self._unload_last()
        next = self._fetch_next()
        #this is redundant but needed for first run
        print(gc.mem_free())
        # gc.collect()
        # next.load()

        # self._cache_next()
        return next