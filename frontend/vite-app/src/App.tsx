import {Layout as AntLayout} from "antd";
import HeaderMenu from "./component-ui/ui-layout/HeaderMenu.tsx";
import MainFooter from "./component-ui/ui-layout/Footer.tsx";
import {LayoutProvider} from "./component-ui/flex-layout/flex-layout-context/LayoutManagerContext.tsx";
import 'flexlayout-react/style/underline.css';
import MainFlexLayout from "./component-ui/flex-layout/MainLayout.tsx";
import {TranslationProvider} from "./translation-handler/translation-context.tsx";
import {StaticDataProvider} from "./global-data-handler/StaticDataContextManager.tsx";
import {SemanticScopeProvider} from "./global-data-handler/semantic-scope/SemanticScopeContextManager.tsx";
import {BuildingDataProvider} from "./global-data-handler/BuildingDataContext.tsx";
import {GraphNetworkDataProvider} from "./global-data-handler/GraphNetworkContextManager.tsx";
import {FeatureFlagProvider} from "./global-data-handler/FeatureFlagContext.tsx";
import {QuarterProvider} from "./global-data-handler/QuarterContext.tsx";
import {RetrofitDataProvider} from "./global-data-handler/RetrofitDataContext.tsx";


const {Content} = AntLayout;

function App() {
    return (
        <FeatureFlagProvider> {/* deployment flags from opt, e.g. the scenario lock on main */}
        <StaticDataProvider> {/* static data we need for both larger Vis components to run */}
            <SemanticScopeProvider> {/* Scope sits above all, everything below keys of scope */}
                <QuarterProvider> {/* all stored quarters with outlines, for the quarter overview */}
                <BuildingDataProvider> {/* Starts on quarterId change */}
                    <GraphNetworkDataProvider> {/* same ^^ */}
                    <RetrofitDataProvider> {/* follows the map quarter, switchable in the calculator */}
                        <TranslationProvider>
                            <LayoutProvider> {/* needs the translation context for the tab titles */}
                                <AntLayout style={{height: "100vh"}}>
                                    <HeaderMenu/>
                                    {/* FlexLayout fills its nearest positioned parent, Content gets its size from the flex column */}
                                    <Content style={{position: "relative"}}>
                                        <MainFlexLayout/>
                                    </Content>
                                    <MainFooter/>
                                </AntLayout>
                            </LayoutProvider>
                        </TranslationProvider>
                    </RetrofitDataProvider>
                    </GraphNetworkDataProvider>
                </BuildingDataProvider>
                </QuarterProvider>
            </SemanticScopeProvider>
        </StaticDataProvider>
        </FeatureFlagProvider>
    )
}

export default App
