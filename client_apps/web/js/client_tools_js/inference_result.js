import { bbox } from './targets/bbox.js';
import { polygon } from './targets/polygon.js';
import { rle } from './targets/rle.js';
import { visualizer } from './visualizer.js';

export class inference_result {
    constructor(pixels, response, alpha = 0.5, thickness = 2) {
        const result = response.result ?? response;
        this.width = pixels.width;
        this.height = pixels.height;
        if (this.width !== result.image_size.width || this.height !== result.image_size.height) throw new Error('Image size mismatch');
        this.pixels = new Uint8ClampedArray(pixels.data);
        this.target_type = result.target_type;
        this.class_ids = [...new Set((this.target_type === 'cls' ? result.targets : Object.keys(result.targets)).map(Number))].sort((a,b) => a-b);
        this.masks = new Map();
        for (const id of this.class_ids) {
            if (this.target_type === 'cls') continue;
            const target = result.targets[id];
            if (this.target_type === 'rle') {
                this.masks.set(id, new rle(target).to_mask(this.width, this.height));
            } else {
                const Target = {bbox, polygon}[this.target_type];
                this.masks.set(id, polygon.to_mask(target.map(coords => new Target(coords)), this.width, this.height, thickness));
            }
        }
        this.visualizer = new visualizer(new Map(this.class_ids.map(id => [id, response.defect_names[id]])), alpha);
    }
    get_masks() { return this.masks; }
    get_legend(class_ids = this.class_ids) { return this.visualizer.get_legend(class_ids); }
    async visualize(class_ids = this.class_ids) {
        const ids = [...new Set(class_ids)].sort((a,b) => a-b);
        const legend = this.get_legend(ids);
        const masks = new Map(ids.filter(id => this.masks.has(id)).map(id => [id, this.masks.get(id)]));
        const data = this.visualizer.visualize(this.pixels, masks);
        const canvas = document.createElement('canvas');
        canvas.width = this.width;
        canvas.height = this.height;
        canvas.getContext('2d').putImageData(new ImageData(data, this.width, this.height), 0, 0);
        const image = await new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('PNG encoding failed')), 'image/png'));
        return [image, legend];
    }
}
