// For all contexts that either have async loads or depend on them and need compute time we provide a general status
// scenario context has its own as its more specific with new cases

export const DataStatus = {
    pending: "pending",
    ready: "ready",
    error: "error",
} as const;
export type DataStatus = (typeof DataStatus)[keyof typeof DataStatus];

// helper type to distinguish data states by its key field
export type KeyedData<K, T> = { key: K; data: T };

// helper function determining the store status
export function resolveStatus<K>(
    target: K | null,
    held: KeyedData<K, unknown> | null,
    failedFor: K | null = null,
): DataStatus {
    if (target === null) return DataStatus.pending;
    if (failedFor === target) return DataStatus.error;
    if (held?.key === target) return DataStatus.ready;
    return DataStatus.pending;
}

// helper function to reliably assign the current data value, avoiding stale states
export function currentData<K, T>(target: K | null, held: KeyedData<K, T> | null): T | null {
    return held !== null && held.key === target ? held.data : null;
}


// Helper for making data that's usually just a list, indexable by a key property to be specified
// making sure K is a valid key of generic Type T
type StringOrNumberKeys<T> = {
    [K in keyof T]: T[K] extends string | number ? K : never;
}[keyof T];

export const makeIndexable = <T, K extends StringOrNumberKeys<T>>(
    array: T[],
    key: K
): { [id: string]: T } => {
    return Object.fromEntries(
        array.map((entry) => [String(entry[key]), entry])
    );
}