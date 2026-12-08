import React, {useContext, useEffect, useMemo, useState} from "react";
import {getQuarters} from "../api-handler/optimization-data-requests.ts";
import {QuarterInfo} from "../api-handler/optimization-data-types.ts";
import {DataStatus} from "./data-helper.ts";


interface QuarterContextProps {
    quarters: QuarterInfo[];
    quarterLookup: Record<string, QuarterInfo>;
    defaultQuarterId: string | null;
    quarterStatus: DataStatus;
    // Quarter picked in the overview: highlighted and flown to on the map, but not entered yet
    previewQuarterId: string | null;
    setPreviewQuarterId: (quarterId: string | null) => void;
}

const QuarterContext = React.createContext<QuarterContextProps | undefined>(undefined);

export const useQuarterContext = () => {
    const context = useContext(QuarterContext);
    if (!context) throw new Error("useQuarterContext must be used within a QuarterProvider");
    return context;
};

/** Display name of a quarter, its id when the backend pipeline stored no title. */
export const quarterLabel = (quarter: QuarterInfo | undefined, fallbackId: string = ""): string =>
    quarter?.name ?? quarter?.quarter_id ?? fallbackId;

/** All quarters stored in the DB (with outlines), fetched once. Independent of the scope, the overview builds on it. */
export const QuarterProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {
    const [quarters, setQuarters] = useState<QuarterInfo[]>([]);
    const [defaultQuarterId, setDefaultQuarterId] = useState<string | null>(null);
    const [quarterStatus, setQuarterStatus] = useState<DataStatus>(DataStatus.pending);
    const [previewQuarterId, setPreviewQuarterId] = useState<string | null>(null);

    useEffect(() => {
        let cancelled = false;
        (async () => {
            try {
                const result = await getQuarters();
                if (cancelled) return;
                setQuarters(result.quarters);
                setDefaultQuarterId(result.default_quarter_id);
                // start on the default quarter (Stadelhofen_Custom if stored), otherwise the first one
                setPreviewQuarterId(prev => prev ?? result.default_quarter_id ?? result.quarters[0]?.quarter_id ?? null);
                setQuarterStatus(DataStatus.ready);
            } catch (error) {
                if (cancelled) return;
                console.error("[QuarterProvider] fetching quarters failed:", error);
                setQuarterStatus(DataStatus.error);
            }
        })();
        return () => {
            cancelled = true;
        };
    }, []);

    const quarterLookup = useMemo(
        () => Object.fromEntries(quarters.map(q => [q.quarter_id, q])),
        [quarters],
    );

    const value = useMemo((): QuarterContextProps => ({
        quarters, quarterLookup, defaultQuarterId, quarterStatus, previewQuarterId, setPreviewQuarterId,
    }), [quarters, quarterLookup, defaultQuarterId, quarterStatus, previewQuarterId]);

    return (
        <QuarterContext.Provider value={value}>
            {children}
        </QuarterContext.Provider>
    );
};
