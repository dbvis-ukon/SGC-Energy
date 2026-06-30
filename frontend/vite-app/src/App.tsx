import {Layout as AntLayout} from "antd";
import {useEffect} from "react";
import HeaderMenu from "./component-ui/ui-layout/HeaderMenu.tsx";
import MainFooter from "./component-ui/ui-layout/Footer.tsx";
import {LayoutProvider, useLayout} from "./component-ui/flex-layout/flex-layout-context/LayoutManagerContext.tsx";
import 'flexlayout-react/style/underline.css';
import MainFlexLayout from "./component-ui/flex-layout/MainLayout.tsx";
import {DataProvider} from "./data-handler-context/data-context.tsx";
import {TranslationProvider} from "./translation-handler-context/translation-context.tsx";
import {useTranslationContext} from "./translation-handler-context/translation-context.tsx";

const {Content} = AntLayout;

const TabNameSync = () => {
    const {t, tl} = useTranslationContext();
    const {changeName} = useLayout();

    useEffect(() => {
        changeName("0", t(tl.homepage.title));
        changeName("1", t(tl.retroFitSelector.short_title));
        changeName("2", t(tl.scenario.title));
        changeName("3", t(tl.imprint.short_title));
        changeName("4", t(tl.privacy_policy.title));
    }, [t]);

    return null;
};

function App() {
    return (
        <div style={{
            display: "flex",
            flexDirection: "column",
            transition: "min-height 0.5s ease-in-out",
            minHeight: "100vh",
            overflow: "hidden"
        }}>
            <div style={{
                display: "flex",
                flexDirection: "column",
                flexGrow: 1,
            }}>
                <DataProvider>
                    <TranslationProvider>
                        <LayoutProvider>
                            <TabNameSync/>
                            <AntLayout style={{height: "100vh"}}>
                                <HeaderMenu/>
                                    <Content style={{padding: 0, overflow: "hidden"}}>
                                        <div style={{height: "100%", position: "relative"}}>
                                            <MainFlexLayout/>
                                        </div>
                                    </Content>
                                <MainFooter/>
                            </AntLayout>
                        </LayoutProvider>
                    </TranslationProvider>
                </DataProvider>
            </div>
        </div>
    )
}

export default App
