export class TimeLogger {
    private start: number;
    private last: number;

    constructor() {
        this.start = performance.now();
        this.last = this.start;
    }

    log(label: string) {
        const now = performance.now();
        const total = now - this.start;
        const delta = now - this.last;
        console.log(`${label}: total=${total.toFixed(2)}ms, delta=${delta.toFixed(2)}ms`);
        this.last = now;
    }
}