import React, {useEffect, useState} from "react";
import {MapDataColorEncodingType, NetworkCarrierType} from "./map-encoding-types.ts";
import {useScenarioState} from "../../data/scenario-context/ScenarioContextManager.tsx";
import {ScenarioOption} from "../../data/scenario-context/scenario-types.ts";
import {Grid} from "antd";
import {BadgeIconSize} from "../../../map-vis/data-badge-builder/icons/icon-helper.ts";
import {
    CONTROL_SIZES,
    MapControlSize
} from "../../../features/option-panels/helper/map-control-styles.ts";


interface MapEncodingContextProps {
    mapDataColorEncoding: MapDataColorEncodingType
    setMapDataColorEncoding: (mapTheme: MapDataColorEncodingType) => void

    networkCarrier: NetworkCarrierType;
    setNetworkCarrier: (mapTheme: NetworkCarrierType) => void;
    showNetwork: boolean;
    setShowNetwork: (show: boolean) => void;

    show3DBuildings: boolean;
    setShow3DBuildings: (show: boolean) => void;

    showBadges: boolean;
    setShowBadges: (show: boolean) => void;
    /** large on desktop, small on phones until the user picks one */
    badgeIconSize: BadgeIconSize;
    setBadgeIconSize: (size: BadgeIconSize) => void;
    /** size of the round map buttons, small on phones and large on desktop until the user picks one */
    mapControlSize: MapControlSize;
    setMapControlSize: (size: MapControlSize) => void;
    /** diameter in px for mapControlSize */
    controlPx: number;
}


const MapEncodingContext = React.createContext<MapEncodingContextProps | undefined>(undefined);

export const useMapEncodingContext = () => {
    const context = React.useContext(MapEncodingContext);
    if (!context) {
        throw new Error("useMapEncodingContext must be used within a MapEncodingProvider");
    }
    return context;
};

export const MapEncodingProvider: React.FC<{ children: React.ReactNode }> = ({children}) => {

    const {selectedScenarioOption} = useScenarioState()

    const [selectedDataColorEncoding, setSelectedDataColorEncoding] = useState<MapDataColorEncodingType>(MapDataColorEncodingType.all)

    const [showNetwork, setShowNetwork] = useState<boolean>(false);
    const [selectedNetworkCarrier, setSelectedNetworkCarrier] = useState<NetworkCarrierType>(NetworkCarrierType.all)

    const [show3DBuildings, setShow3DBuildings] = useState<boolean>(true);

    const [showBadges, setShowBadges] = useState<boolean>(true);
    const screens = Grid.useBreakpoint();
    const [userBadgeIconSize, setBadgeIconSize] = useState<BadgeIconSize>();
    const badgeIconSize = userBadgeIconSize ?? (screens.md ? BadgeIconSize.Large : BadgeIconSize.Small);
    const [userMapControlSize, setMapControlSize] = useState<MapControlSize>();
    const mapControlSize = userMapControlSize ?? (screens.md ? MapControlSize.Large : MapControlSize.Small);

    useEffect(() => {
        if (selectedScenarioOption === ScenarioOption.input) {
            setSelectedDataColorEncoding(MapDataColorEncodingType.all)
        }
    }, [selectedScenarioOption]);

    return <MapEncodingContext.Provider value={{
        mapDataColorEncoding: selectedDataColorEncoding,
        setMapDataColorEncoding: setSelectedDataColorEncoding,

        networkCarrier: selectedNetworkCarrier,
        setNetworkCarrier: setSelectedNetworkCarrier,
        showNetwork,
        setShowNetwork,

        show3DBuildings,
        setShow3DBuildings,

        showBadges,
        setShowBadges,
        badgeIconSize,
        setBadgeIconSize,

        mapControlSize,
        setMapControlSize,
        controlPx: CONTROL_SIZES[mapControlSize],
    }}>
        {children}
    </MapEncodingContext.Provider>;
};
