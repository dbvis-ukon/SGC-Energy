import React from 'react';
import {Layout} from 'antd';
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";


const {Footer} = Layout;

const MainFooter: React.FC = () => {

    const {t, tl} = useTranslationContext()

    return (
        <Footer style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '16px',
            backgroundColor: 'white',
            color: 'rgba(0, 0, 0, 0.45)',
            fontSize: '12px',
            padding: '0 16px',
            height: '32px',
            borderTop: '1px solid #f0f0f0',
            // narrow screens: one line that scrolls sideways instead of wrapping out of the 32px bar
            whiteSpace: 'nowrap',
            overflowX: 'auto',
            overflowY: 'hidden',
            scrollbarWidth: 'none',
        }}>
            <span></span>
            <span style={{flexShrink: 0}}>© {new Date().getFullYear()} {t(tl.footer.copyright)}</span>
        </Footer>
    );
};

export default MainFooter;