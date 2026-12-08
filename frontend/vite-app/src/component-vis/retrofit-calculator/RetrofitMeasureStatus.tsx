import React from "react";
import {Radio} from "antd";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";

export type MeasureStatus = "none" | "pre" | "planned";

// Maps pre_applied/to_apply flags to a single status, pre_applied wins.
export const statusFromFlags = (pre: boolean, planned: boolean): MeasureStatus =>
    pre ? "pre" : planned ? "planned" : "none";

interface RetrofitMeasureStatusProps {
    value: MeasureStatus;
    onChange: (status: MeasureStatus) => void;
}

// Three-way selector whether a measure is absent, existing or planned.
const RetrofitMeasureStatus: React.FC<RetrofitMeasureStatusProps> = ({value, onChange}) => {
    const {t, tl} = useTranslationContext();

    return (
        <div className="field-group">
            <label>{t(tl.retroFitSelector.measure_status)}</label>
            <Radio.Group
                value={value}
                options={[
                    {value: "none", label: t(tl.retroFitSelector.status_none)},
                    {value: "pre", label: t(tl.retroFitSelector.status_pre)},
                    {value: "planned", label: t(tl.retroFitSelector.status_planned)},
                ]}
                onChange={(e) => onChange(e.target.value as MeasureStatus)}
                orientation="vertical"
            />
        </div>
    );
};

export default RetrofitMeasureStatus;
