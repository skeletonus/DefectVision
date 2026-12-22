export class visualizer {
    constructor(defect_names, alpha = 0.5) {
        this.defect_names = defect_names;
        this.alpha = alpha;
        this.colors = new Map();
        const ids = [...defect_names.keys()].sort((a,b) => a-b);
        ids.forEach((id, i) => {
            const h = Math.floor(180 * i / ids.length) / 30;
            const x = 255 * (1 - Math.abs(h % 2 - 1));
            const rgb = [[255,x,0],[x,255,0],[0,255,x],[0,x,255],[x,0,255],[255,0,x]][Math.floor(h)].map(Math.round);
            this.colors.set(id, rgb);
        });
    }
    visualize(pixels, masks) {
        const result = new Uint8ClampedArray(pixels);
        for (const [id, target] of masks) {
            const color = this.colors.get(id);
            for (let i = 0; i < target.pixels.length; i++) {
                if (!target.pixels[i]) continue;
                for (let c = 0; c < 3; c++) {
                    const j = i * 4 + c;
                    result[j] = Math.floor((1 - this.alpha) * result[j] + this.alpha * color[c]);
                }
            }
        }
        return result;
    }
    get_legend(ids = [...this.colors.keys()]) {
        return new Map(ids.map(id => {
            const [r,g,b] = this.colors.get(id);
            return [(r << 16) | (g << 8) | b, this.defect_names.get(id)];
        }));
    }
}
