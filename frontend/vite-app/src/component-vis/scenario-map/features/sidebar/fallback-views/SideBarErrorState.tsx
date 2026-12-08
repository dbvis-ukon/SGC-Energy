import {ContainerOutlined} from "@ant-design/icons";
import {ScenarioOption, ScenarioOptionsNamingMap} from "../../../contexts/data/scenario-context/scenario-types.ts";
import {useTranslationContext} from "../../../../../translation-handler/translation-context.tsx";


interface ErrorScenarioStateProps {
    option: ScenarioOption
    solverError: string
}


const SideBarErrorState = (
    {
        option,
        solverError
    }: ErrorScenarioStateProps
) => {

    const {t, tl} = useTranslationContext();

    return (
        <>
            <div className="mt-6"
                 style={{display: "flex", alignItems: "center", flexDirection: "column"}}
            >
                <ContainerOutlined style={{fontSize: 50}}/>
                <h2>
                    {t(tl.scenario.sidebar_error) + " \"" + t(ScenarioOptionsNamingMap[option]) + "\"..."}
                </h2>
                {solverError !== "" && (
                    <span style={{color: "#ccc", fontSize: 13}}>
                        {t(tl.scenario.sidebar_error_status_prefix) + " \"" + solverError + "\"."}
                    </span>
                )}
            </div>
        </>)

}

export default SideBarErrorState;

