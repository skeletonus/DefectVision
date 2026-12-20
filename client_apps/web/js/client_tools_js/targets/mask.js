export class mask {
    constructor(width, height, pixels = new Uint8Array(width * height)) {
        this.width = width;
        this.height = height;
        this.pixels = pixels;
    }
}
