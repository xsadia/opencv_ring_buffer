class RingBuffer:
    def __init__(self, size=30):
        if size <= 0:
            raise ValueError("RingBuffer size must be positive")

        self.size = size
        self.head = 0
        self.tail = 0
        self.count = 0
        self.buffer = [None] * size
    
    def enqueue(self, item):
        if self.count == self.size:
            self.head = (self.head + 1) % self.size
        else:
            self.count += 1
        
        self.buffer[self.tail] = item
        self.tail = (self.tail + 1) % self.size

    def peek_oldest(self):
        if self.count == 0:
            return None

        return self.buffer[self.head]

    def dequeue(self):
        if self.count == 0:
            return None

        item = self.buffer[self.head]
        self.buffer[self.head] = None
        self.head = (self.head + 1) % self.size
        self.count -= 1
        return item

    def get_all_frames(self):
        if self.count == 0:
            return []
        
        frames = []
        idx = self.head
        for _ in range(self.count):
            frames.append(self.buffer[idx])
            idx = (idx + 1) % self.size
        return frames
