import {CleanRetrofitCostType} from "../../api-handler/optimization-data-types.ts";
import React from "react";
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";
import {Row, Col} from "antd";


interface RetrofitSolutionHeatingProps {
    currSolution: CleanRetrofitCostType
}


const RetrofitSolutionHeating: React.FC<RetrofitSolutionHeatingProps> = (
    {
        currSolution,
    }: RetrofitSolutionHeatingProps
) => {

    const { t, tl, numberFormatHelper } = useTranslationContext();

    return (
        <div>
            <Row align="middle" gutter={16} wrap={true} style={{ width: "100%" }}>
                <Col flex="120px">
                    <span style={{ fontWeight: 600, display: "block", wordBreak: "normal" }}>
                        {t(tl.retroFitResult.heating_hp)}
                    </span>
                </Col>
                <Col flex="auto">
                    <Row gutter={[24, 8]} wrap={true}>
                        <Col flex="200px">
                            <span style={{ fontSize: 12, color: "#888" }}>
                                {t(tl.retroFitResult.cost_install)}
                            </span>
                            <br />
                            <span style={{ fontWeight: 500 }}>
                                {numberFormatHelper(currSolution.new.hp_install_phi_costs, 2)}
                                {" "}{t(tl.units.euro)}
                            </span>
                        </Col>
                        <Col flex="200px">
                            <span style={{ fontSize: 12, color: "#888" }}>
                                {t(tl.retroFitResult.heating_load)}
                            </span>
                            <br />
                            <span style={{ fontWeight: 500 }}>
                                {numberFormatHelper(currSolution.new.Phi_h_max / 1000, 2)}
                                {" "}{t(tl.units.kwatt)}
                            </span>
                        </Col>
                        <Col flex="200px">
                            <span style={{ fontSize: 12, color: "#888" }}>
                                {t(tl.retroFitResult.energy_costs_year)}
                            </span>
                            <br />
                            <span style={{ fontWeight: 500 }}>
                                {numberFormatHelper(currSolution.new.energy_costs_year_hp, 2)}
                                {" "}{t(tl.units.euro_year_short)}
                            </span>
                        </Col>
                    </Row>
                </Col>
            </Row>

            <Row align="middle" gutter={16} wrap={true} style={{ width: "100%", marginTop: "1.5em" }}>
                <Col flex="120px">
                    <span style={{ fontWeight: 600, display: "block", wordBreak: "normal" }}>
                        {t(tl.retroFitResult.heating_dh)}
                    </span>
                </Col>
                <Col flex="auto">
                    <Row gutter={[24, 8]} wrap={true}>
                        <Col flex="200px">
                            <span style={{ fontSize: 12, color: "#888" }}>
                                {t(tl.retroFitResult.cost_install)}
                            </span>
                            <br />
                            <span style={{ fontWeight: 500 }}>
                                {numberFormatHelper(currSolution.install_costs.dh_install ?? 0, 2)}
                                {" "}{t(tl.units.euro)}
                            </span>
                        </Col>
                        <Col flex="200px">
                            <span style={{ fontSize: 12, color: "#888" }}>
                                {t(tl.retroFitResult.cost_connect)}
                            </span>
                            <br />
                            <span style={{ fontWeight: 500 }}>
                                {numberFormatHelper(currSolution.install_costs.dh_connect ?? 0, 2)}
                                {" "}{t(tl.units.euro)}
                            </span>
                        </Col>
                        <Col flex="200px">
                            <span style={{ fontSize: 12, color: "#888" }}>
                                {t(tl.retroFitResult.energy_costs_year)}
                            </span>
                            <br />
                            <span style={{ fontWeight: 500 }}>
                                {numberFormatHelper(currSolution.new.energy_costs_year_dh, 2)}
                                {" "}{t(tl.units.euro_year_short)}
                            </span>
                        </Col>
                    </Row>
                </Col>
            </Row>
        </div>
    )
}

export default RetrofitSolutionHeating;