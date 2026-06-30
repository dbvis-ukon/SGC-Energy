import {Spin} from 'antd';
import {LoadingOutlined} from '@ant-design/icons';
import {useEffect, useState} from "react";

import "./Loading.css"

const LoadingOverlay = ({visible}: { visible: boolean }) => {
    const [shouldRender, setShouldRender] = useState(visible);

    useEffect(() => {
        if (visible) {
            // eslint-disable-next-line react-hooks/set-state-in-effect
            setShouldRender(true);
        } else {
            // Wait for the fade-out transition to finish
            const timeout = setTimeout(() => setShouldRender(false), 500); // match CSS duration
            return () => clearTimeout(timeout);
        }
    }, [visible]);

    if (!shouldRender) return null;

    return (
        <div className={`loading-overlay ${visible ? 'fade-in' : 'fade-out'}`}>
            <div style={{textAlign: 'center'}}>
                <Spin indicator={<LoadingOutlined style={{fontSize: 48}} spin/>}/>
                <div style={{marginTop: 16, fontSize: 16, color: '#555'}}>
                    Loading map...
                </div>
            </div>
        </div>
    );
};


export default LoadingOverlay;