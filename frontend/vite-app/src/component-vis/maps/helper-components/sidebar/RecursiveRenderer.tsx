import React from "react";

interface RenderProps {
    data: any;
    nameMap?: Record<string, string>;
    unitMap?: Record<string, string>;
    depth?: number;
    inheritedUnit?: string;
}

const isZeroish = (val: any): boolean => {
    if (val === 0) return true;
    if (val === null || val === undefined) return true;
    if (typeof val === "object") {
        return Object.values(val).every(isZeroish);
    }
    return false;
};

const formatValue = (val: any): string => {
    if (typeof val === "number") {
        return Number(val.toFixed(3)).toString();
    }
    return String(val);
};

const RecursiveRenderer: React.FC<RenderProps> = ({
                                                      data,
                                                      nameMap = {},
                                                      unitMap = {},
                                                      depth = 0,
                                                      inheritedUnit = "",
                                                  }) => {
    if (data === null || data === undefined || isZeroish(data)) {
        return null;
    }

    if (typeof data !== "object") {
        return <span>{formatValue(data)}</span>;
    }

    const fontSize = Math.max(14 - depth, 10);

    return (
        <div>
            {Object.entries(data)
                .filter(([_, value]) => !isZeroish(value))
                .map(([key, value], idx) => {
                    const label = nameMap[key] ?? key;

                    // current key may define a new unit
                    const currentUnit = unitMap[key] ?? inheritedUnit;

                    const isLeaf = typeof value !== "object" || value === null;

                    return (
                        <div key={idx} style={{fontSize}}>
                            {isLeaf ? (
                                // leaf → key : value + inherited or own unit
                                <div
                                    style={{
                                        display: "grid",
                                        gridTemplateColumns: "auto 1fr",
                                        gap: "8px",
                                        marginBottom: "2px",
                                    }}
                                >
                  <span
                      style={{
                          paddingLeft: depth * 16,
                          fontWeight: depth === 0 ? 600 : 500,
                          marginBottom: "4px"
                      }}
                  >
                    {label}
                  </span>
                                    <span style={{textAlign: "right"}}>
                    {formatValue(value)} {currentUnit}
                  </span>
                                </div>
                            ) : (
                                // object → title row + children below
                                <div style={{marginBottom: "4px"}}>
                                    <div
                                        style={{
                                            paddingLeft: depth * 16,
                                            fontWeight: depth === 0 ? 600 : 500,
                                            marginBottom: "2px",
                                        }}
                                    >
                                        {label}
                                    </div>
                                    <RecursiveRenderer
                                        data={value}
                                        nameMap={nameMap}
                                        unitMap={unitMap}
                                        depth={depth + 1}
                                        inheritedUnit={currentUnit} // pass unit down
                                    />
                                </div>
                            )}
                        </div>
                    );
                })}
        </div>
    );
};

export default RecursiveRenderer;