import {Spin} from "antd";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";
import {ScenarioOption, ScenarioOptionsNamingMap} from "../../../contexts/data/scenario-context/scenario-types.ts";


interface LoadingScenarioStateProps {
    option: ScenarioOption
}


const SideBarLoadingState = (
    {option}: LoadingScenarioStateProps
) => {

    const {t, tl} = useTranslationContext();

    return (
        <>
            <div className="mt-6"
                 style={{display: "flex", alignItems: "center", flexDirection: "column", gap: "1rem"}}
            >
                <Spin size="large"/>
                {option !== ScenarioOption.input ? (
                    <h2>
                        {t(tl.scenario.sidebar_scenario_loading)
                            + " \""
                            + t(ScenarioOptionsNamingMap[option])
                            + "\"..."}
                    </h2>

                ) : (
                    <h2>
                        {" \""
                            + t(ScenarioOptionsNamingMap[option])
                            + "\" "
                            + t(tl.scenario.sidebar_generic_loading)
                            + "..."}
                    </h2>
                )}

            </div>
        </>)

}

export default SideBarLoadingState;

