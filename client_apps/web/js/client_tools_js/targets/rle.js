import { mask } from './mask.js';

export class rle {
    constructor(code) { this.code = code; }
    to_mask(width, height) {
        const result = new mask(width, height);
        for (let i = 0; i < this.code.length; i += 2) {
            const end = this.code[i] - 1 + this.code[i + 1];
            for (let p = this.code[i] - 1; p < end; p++) {
                const x = Math.floor(p / height), y = p % height;
                result.pixels[y * width + x] = 1;
            }
        }
        return result;
    }
}
