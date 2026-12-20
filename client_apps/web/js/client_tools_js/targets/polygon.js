import { mask } from './mask.js';

export class polygon {
    constructor(coords) { this.coords = coords; }
    draw(ctx) {
        ctx.beginPath();
        ctx.moveTo(this.coords[0][0] + 0.5, this.coords[0][1] + 0.5);
        for (const [x, y] of this.coords.slice(1)) ctx.lineTo(x + 0.5, y + 0.5);
        ctx.closePath();
        ctx.stroke();
    }
    static to_mask(targets, width, height, thickness) {
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d', {willReadFrequently: true});
        ctx.strokeStyle = '#fff';
        ctx.lineWidth = thickness;
        ctx.lineJoin = 'round';
        ctx.lineCap = 'round';
        for (const target of targets) target.draw(ctx);
        const rgba = ctx.getImageData(0, 0, width, height).data;
        const result = new mask(width, height);
        for (let i = 0; i < result.pixels.length; i++) result.pixels[i] = rgba[i * 4 + 3] >= 128 ? 1 : 0;
        return result;
    }
}
