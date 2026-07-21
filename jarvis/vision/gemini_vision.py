from .vision import Vision


class GeminiVision(Vision):
    async def describe(self, image: bytes, context=None):
        raise NotImplementedError
