import {Layout as FlexLayout} from "flexlayout-react";
import {factory} from "./WidgetFactory.tsx";
import {useLayout} from "./flex-layout-context/layout-hooks.ts";


const MainFlexLayout = () => {
    const {currLayoutModel, layoutRef} = useLayout();

    return (
        <FlexLayout ref={layoutRef} model={currLayoutModel} factory={factory}/>
    );
};


export default MainFlexLayout;
