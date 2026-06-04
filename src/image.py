import gc
import os
import math

class Image:
    def __init__(self, path: str, frame_time: int, transition: str | None = None):
        self.path = path
        self.frame_time = frame_time
        self.frame_size = os.stat(path)[6]
        self.transition = transition

    def load_into(self, buffer: bytearray, dt_ms: int = 0) -> int:
        print(f"Loading image: {self.path}")
        with open(self.path, "rb") as f:
            view = memoryview(buffer)[:self.frame_size]
            return f.readinto(view)

    def load_preview(self, buffer: bytearray) -> int:
        return self.load_into(buffer)

    def is_complete(self) -> bool:
        return True

    def unload(self):
        pass

class ScrollingImage(Image):
    def __init__(
        self,
        path: str,
        frame_time: int,
        scroll_speed: float,
        display_width: int = 64,
        display_height: int = 64,
        transition: str | None = None,
    ):
        super().__init__(path, frame_time, transition)
        self.scroll_speed = scroll_speed
        self._scroll_pos = 0.0
        self._scroll_total = 0.0
        self._file = None

        # Preserve full source size, but set frame_size to the display buffer size.
        self.source_size = self.frame_size
        self.display_width = display_width
        self.display_height = display_height
        self.frame_size = self.display_width * self.display_height * 3

        self.source_width = self.source_size // (self.display_height * 3)
        self.source_height = self.display_height

        self.source_row_bytes = self.source_width * 3
        self.display_row_bytes = self.display_width * 3

    def _load_at_offset(self, buffer: bytearray, offset: int) -> int:
        mv = memoryview(buffer)
        offset_bytes = (offset % self.source_width) * 3

        if self._file is None:
            self._file = open(self.path, "rb")

        f = self._file
        for y in range(self.display_height):
            src_row_start = y * self.source_row_bytes
            dst_row_start = y * self.display_row_bytes
            if offset_bytes == 0:
                f.seek(src_row_start)
                f.readinto(mv[dst_row_start:dst_row_start + self.display_row_bytes])
            else:
                f.seek(src_row_start + offset_bytes)
                first_len = min(self.source_row_bytes - offset_bytes, self.display_row_bytes)
                f.readinto(mv[dst_row_start:dst_row_start + first_len])

                remaining = self.display_row_bytes - first_len
                if remaining > 0:
                    f.seek(src_row_start)
                    f.readinto(mv[dst_row_start + first_len:dst_row_start + self.display_row_bytes])

        return self.frame_size

    def load_into(self, buffer: bytearray, dt_ms: int = 0) -> int:
        offset = int(self._scroll_pos)
        if offset >= self.source_width:
            offset = self.source_width - 1
        if offset < 0:
            offset = 0
        bytes_read = self._load_at_offset(buffer, offset)
        delta = self.scroll_speed * (dt_ms / 1000.0)
        self._scroll_pos += delta
        self._scroll_total += delta
        return bytes_read

    def load_preview(self, buffer: bytearray) -> int:
        offset = int(self._scroll_pos)
        if offset >= self.source_width:
            offset = self.source_width - 1
        if offset < 0:
            offset = 0
        return self._load_at_offset(buffer, offset)

    def is_complete(self) -> bool:
        return self._scroll_total >= self.source_width - self.display_width

    def unload(self):
        if self._file is not None:
            self._file.close()
            self._file = None
        self._scroll_pos = 0.0
        self._scroll_total = 0.0

class GifImage(Image):
    def __init__(
        self,
        path: str,
        frame_count: int,
        frame_delay: int,
        repeat: int = 1,
        transition: str | None = None,
    ):
        super().__init__(path, frame_delay, transition)
        self.frame_count = frame_count
        self.frame_delay = frame_delay
        self.repeat = max(1, repeat)
        self.frame_size = os.stat(path)[6] // frame_count
        self._frame_index = 0
        self._loops_done = 0
        self._file = None

    def load_into(self, buffer: bytearray, dt_ms: int = 0) -> int:
        if self._file is None:
            self._file = open(self.path, "rb")

        view = memoryview(buffer)[:self.frame_size]
        bytes_read = self._file.readinto(view)
        self._frame_index += 1

        if self._frame_index >= self.frame_count:
            self._loops_done += 1
            if self._loops_done >= self.repeat:
                self.unload()
            else:
                self._frame_index = 0
                if self._file is not None:
                    self._file.seek(0)

        return bytes_read

    def load_preview(self, buffer: bytearray) -> int:
        with open(self.path, "rb") as f:
            view = memoryview(buffer)[:self.frame_size]
            return f.readinto(view)
    
    def unload(self):
        if self._file is not None:
            self._file.close()
            self._file = None
        self._frame_index = 0
        self._loops_done = 0

    def is_complete(self) -> bool:
        return self._frame_index == 0 and self._loops_done == 0
    


class Slideshow:
    def __init__(
        self,
        jsonData: list[dict],
        working_buffer: bytearray,
        upcoming_buffer: bytearray,
        display_width: int = 64,
        display_height: int = 64,
    ):
        self.images = []
        self.counter = -1
        self.current = None
        self.current_index = None
        self.upcoming = None
        self.upcoming_index = None
        for item in jsonData:
            if item["type"] == "image":
                self.images.append(
                    Image(
                        f"binaries/{item['file']}.bin",
                        item["frame_time"],
                        item.get("transition"),
                    )
                )
            elif item["type"] == "scroll":
                self.images.append(
                    ScrollingImage(
                        f"binaries/{item['file']}.bin",
                        item.get("frame_time", 0),
                        item["scroll_speed"],
                        display_width,
                        display_height,
                        item.get("transition"),
                    )
                )
            elif item["type"] == "gif":
                self.images.append(
                    GifImage(
                        f"binaries/{item['file']}.bin",
                        item["frame_count"],
                        item["frame_delay"],
                        item.get("repeat", 1),
                        item.get("transition"),
                    )
                )

        self.buffer_size = max(image.frame_size for image in self.images)
        self.working_buffer = working_buffer
        self.upcoming_buffer = upcoming_buffer
        self.buffer = self.working_buffer
    
    def _fetch_next(self) -> Image | GifImage:
        self.counter = (self.counter + 1) % len(self.images)
        gc.collect()
        return self.images[self.counter]

    def _prepare_upcoming(self):
        if self.current_index is None:
            return
        next_index = (self.current_index + 1) % len(self.images)
        if self.upcoming_index == next_index:
            return

        self.upcoming_index = next_index
        self.upcoming = self.images[self.upcoming_index]
        self.upcoming.load_preview(self.upcoming_buffer)

    def next(self, dt_ms: int) -> Image | GifImage:
        if self.current is None:
            self.current = self._fetch_next()
            self.current_index = self.counter
            dt_ms = 0

        self.current.load_into(self.working_buffer, dt_ms)
        current_image = self.current

        self._prepare_upcoming()

        if self.current.is_complete():
            self.current.unload()
            self.current = None

        return current_image