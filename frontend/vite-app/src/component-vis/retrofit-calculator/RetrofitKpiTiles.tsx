import React from "react";


export interface KpiTile {
    label: React.ReactNode;
    value: React.ReactNode;
    change?: string;
    sub: React.ReactNode;
}

interface RetrofitKpiTilesProps {
    tiles: KpiTile[]
}


// Renders centered KPI tiles (label, value with optional change, sub line) in a grid.
const RetrofitKpiTiles: React.FC<RetrofitKpiTilesProps> = ({tiles}: RetrofitKpiTilesProps) => (
    <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
        gap: 16,
        marginTop: 24,
    }}>
        {tiles.map((k, i) => (
            <div key={i} style={{textAlign: "center"}}>
                <div style={{fontSize: 12, color: "#888"}}>{k.label}</div>
                <div style={{fontSize: 18, fontWeight: 600, marginTop: 4}}>
                    {k.value}
                    {k.change && (
                        <span style={{fontSize: 13, fontWeight: 500, color: "#2e7d32", marginLeft: 8}}>
                            {k.change}
                        </span>
                    )}
                </div>
                <div style={{fontSize: 12, color: "#888", marginTop: 4}}>{k.sub}</div>
            </div>
        ))}
    </div>
);

export default RetrofitKpiTiles;
