export const makeCube = (
    offset: [number, number, number] = [0,0,0],
    size = 15
): { positions: number[]; indices: number[] } => {
    const [ox, oy, oz] = offset;
    const h = size / 2;

    const positions = [
        // bottom
        ox - h, oy - h, oz,
        ox + h, oy - h, oz,
        ox + h, oy + h, oz,
        ox - h, oy + h, oz,

        // top
        ox - h, oy - h, oz + size,
        ox + h, oy - h, oz + size,
        ox + h, oy + h, oz + size,
        ox - h, oy + h, oz + size,
    ];

    const indices = [
        // bottom
        0, 1, 2, 0, 2, 3,
        // top
        4, 6, 5, 4, 7, 6,
        // sides
        0, 4, 5, 0, 5, 1,
        1, 5, 6, 1, 6, 2,
        2, 6, 7, 2, 7, 3,
        3, 7, 4, 3, 4, 0
    ];

    return { positions, indices };
}