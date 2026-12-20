import { polygon } from './polygon.js';

export class bbox extends polygon {
    constructor([x0, y0, x1, y1]) {
        x0 = Math.floor(x0); y0 = Math.floor(y0);
        x1 = Math.ceil(x1) - 1; y1 = Math.ceil(y1) - 1;
        super([[x0,y0],[x1,y0],[x1,y1],[x0,y1]]);
    }
    draw(ctx) {
        const [[x0,y0],,[x1,y1]] = this.coords;
        if (x0 === x1 && y0 === y1) {
            ctx.fillStyle = '#fff';
            ctx.fillRect(x0, y0, 1, 1);
        } else super.draw(ctx);
    }
}
