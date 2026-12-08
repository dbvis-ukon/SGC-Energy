import {TabNode} from 'flexlayout-react';
import DebugWidget from "./example-components/DebugComponent.tsx";
import {LayoutTab} from "./flex-layout-context/layout-tabs.ts";

import RetrofitWrapper from "../../component-vis/retrofit-calculator/RetrofitWrapper.tsx";
import ImprintPage from "../../component-pages/ImprintPage/Imprint.tsx";
import PrivacyPolicy from "../../component-pages/PrivacyPolicyPage/PrivacyPolicy.tsx";
import LandingPage from "../../component-pages/LandingPage/LandingPage.tsx";
import ScenarioMapWrapper from "../../component-vis/scenario-map/ScenarioMapWrapper.tsx";
import PageBackground from "../../component-pages/PageBackground.tsx";
import SourcesPage from "../../component-pages/SourcesPage/SourcesPage.tsx";


/**
 * Function used in MainLayout (FlexLayout Component) to create new windows using the component field as identifier.
 * Here we define what each component shall entail and return the corresponding div/tsx component to be inserted.
 * The switch is exhaustive over LayoutTab, so adding a tab without a case here fails to compile.
 * **/
export const factory = (node: TabNode) => {
    const component = node.getComponent() as LayoutTab;
    switch (component) {
        case LayoutTab.Debug:
            return <DebugWidget currNode={node}/>;
        case LayoutTab.Home:
            return <PageBackground node={node}><LandingPage/></PageBackground>;
        case LayoutTab.ScenarioMap:
            return <ScenarioMapWrapper/>
        case LayoutTab.RetrofitCalculator:
            return <PageBackground node={node}><RetrofitWrapper/></PageBackground>
        case LayoutTab.Sources:
            return <PageBackground node={node}><SourcesPage/></PageBackground>
        case LayoutTab.Imprint:
            return <PageBackground node={node}><ImprintPage/></PageBackground>
        case LayoutTab.PrivacyPolicy:
            return <PageBackground node={node}><PrivacyPolicy/></PageBackground>
        default: {
            // only reachable if a node carries a component string that isn't a LayoutTab
            const unknown: never = component;
            return <div>Unknown component: {String(unknown)}</div>;
        }
    }

};
