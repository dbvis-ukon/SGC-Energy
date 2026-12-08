import {LayerExtension} from '@deck.gl/core';


export type TintOpts = {
    ground: [number, number, number];
    line: [number, number, number];
    lo?: number;
    hi?: number;
    gamma?: number;
};

const glVec3 = ([r, g, b]: [number, number, number]) =>
    `vec3(${(r / 255).toFixed(4)}, ${(g / 255).toFixed(4)}, ${(b / 255).toFixed(4)})`;

export class TileTintExtension extends LayerExtension<TintOpts> {
    static get componentName() {
        return 'TileTintExtension';
    }

    getShaders(this: unknown, extension: TileTintExtension) {
        const {ground, line, lo = 0.04, hi = 0.45, gamma = 1} = extension.opts;

        // gamma < 1 pulls mid/low tones toward `line`, gamma > 1 toward `ground`
        const curve =
            gamma === 1 ? '' : `\n                    t = pow(t, ${gamma.toFixed(4)});`;

        return {
            inject: {
                'fs:DECKGL_FILTER_COLOR': `
                    float lum = dot(color.rgb, vec3(0.299, 0.587, 0.114));
                    float t = smoothstep(${lo.toFixed(4)}, ${hi.toFixed(4)}, lum);${curve}
                    color.rgb = mix(${glVec3(ground)}, ${glVec3(line)}, t);
                `,
            },
        };
    }
}

