import test from 'node:test';
import assert from 'node:assert/strict';
import { inference_result } from './index.js';
import { bbox } from './targets/bbox.js';
const pixels = {width: 3, height: 2, data: new Uint8ClampedArray(24).fill(100)};
const response = {image_size:{width:3,height:2},target_type:'rle',targets:{1:[2,3]},defect_names:{1:'Scratch'}};
test('RLE column-major and blending', () => {
    const result = new inference_result(pixels,response);
    assert.deepEqual([...result.get_masks().get(1).pixels],[0,1,0,1,1,0]);
    assert.equal(result.get_legend().get(0xff0000),'Scratch');
    const output = result.visualizer.visualize(result.pixels,result.masks);
    assert.deepEqual([...output.slice(4,8)],[177,50,50,100]);
    assert.equal(pixels.data[4],100);
});
test('nested response, classification and empty results', () => {
    for (const targets of [[1],[]]) {
        const result = new inference_result(pixels,{result:{...response,target_type:'cls',targets},defect_names:response.defect_names});
        assert.equal(result.get_masks().size,0);
        assert.equal(result.get_legend().size,targets.length);
        assert.deepEqual(result.visualizer.visualize(result.pixels,result.masks),pixels.data);
    }
});
test('bbox exclusive coordinates', () => assert.deepEqual(new bbox([0.2,1,3,4]).coords,[[0,1],[2,1],[2,3],[0,3]]));
