import {TabNode} from 'flexlayout-react';
import DebugWidget from "./example-components/DebugComponent.tsx";
import DefaultWidget from "./example-components/DefaultComponent.tsx";
import ScenarioMapWrapper from "../../component-vis/maps/scenario-map/ScenarioMapWrapper.tsx";
import RetrofitWrapper from "../../component-vis/retrofit-calculator/RetrofitWrapper.tsx";
import ImprintPage from "../../component-pages/ImprintPage/Imprint.tsx";
import PrivacyPolicy from "../../component-pages/PrivacyPolicyPage/PrivacyPolicy.tsx";
import LandingPage from "../../component-pages/LandingPage/LandingPage.tsx";


/**
 * Function used in MainLayout (FlexLayout Component) to create new windows using the component field as identifier.
 * Here we define what each component shall entail and return the corresponding div/tsx component to be inserted
 * **/
export const factory = (node: TabNode) => {
    const component = node.getComponent();
    switch (component) {
        case 'debug':
            return <DebugWidget currNode={node}/>;
        case 'home':
            return <LandingPage currNode={node}/>;
        case 'map-scenario-vis':
            return <ScenarioMapWrapper currNode={node}/>
        case 'retrofit-calculator':
            return <RetrofitWrapper currNode={node}/>
        case 'imprint':
            return <ImprintPage currNode={node}/>
        case 'privacy-policy':
            return <PrivacyPolicy currNode={node}/>
        case 'default':
        default:
            return <DefaultWidget message={node.getName()}/>;

    }

};
