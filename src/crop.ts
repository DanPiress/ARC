// A cover crop of a journey frame, shared by the page (WEBP frames) and the video decoding worker.

/** Source rectangle to copy, and the size to scale it to when that differs from the rectangle. */
export interface Crop {
  sx: number;
  sy: number;
  sw: number;
  sh: number;
  resizeWidth?: number;
  resizeHeight?: number;
}

/** Copies the crop out of a decoded frame or image file as an ImageBitmap (decoding a file off the main thread). */
export function cropBitmap(src: ImageBitmapSource, c: Crop): Promise<ImageBitmap> {
  return c.resizeWidth && c.resizeHeight
    ? createImageBitmap(src, c.sx, c.sy, c.sw, c.sh, {
        resizeWidth: c.resizeWidth,
        resizeHeight: c.resizeHeight,
        resizeQuality: 'high',
      })
    : createImageBitmap(src, c.sx, c.sy, c.sw, c.sh);
}
