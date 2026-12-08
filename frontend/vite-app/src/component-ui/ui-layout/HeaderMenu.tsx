import React from 'react';
import {Layout, Switch, Tooltip} from 'antd';

import {LocaleSwitcher} from "./LocaleSwitcher.tsx";
import {useFeatureFlags} from "../../global-data-handler/FeatureFlagContext.tsx";
import {useTranslationContext} from "../../translation-handler/translation-context.tsx";

const {Header} = Layout;

const HeaderMenu: React.FC = () => {

    const {t, tl} = useTranslationContext()
    const {isDevBuild, devPreviewLock, setDevPreviewLock, serverScenarioLock} = useFeatureFlags()

    return (
        <Header style={{
            display: 'flex',
            alignItems: 'center',
            backgroundColor: '#C25964',
            color: 'white',
            padding: 0,
            height: "48px"
        }}>

            <div style={{display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              <span
                  style={{
                      marginLeft: '10px',
                      display: 'flex',
                      flexWrap: 'wrap',
                      alignItems: 'baseline',
                      gap: '0 0.35em',
                      fontSize: 'clamp(13px, 2vw, 20px)',
                      lineHeight: 1.3,
                  }}
              >
                <span style={{fontWeight: 'bold'}}>{t(tl.header.title)}</span>
                <span>{t(tl.header.subtitle)}</span>
              </span>
            </div>

            {/* Dev only: preview the locked main UI locally, not part of the built image */}
            {isDevBuild && (
                <div style={{marginLeft: 'auto', marginRight: 12, display: 'flex', alignItems: 'center', gap: 6}}>
                    <Tooltip title={`opt scenario_lock: ${serverScenarioLock ?? "unknown"}`}>
                        <span style={{fontSize: 12}}>DEV: preview main lock</span>
                    </Tooltip>
                    <Switch size="small" checked={devPreviewLock} onChange={setDevPreviewLock}/>
                </div>
            )}

            {/* Locale Switcher — pushed to the far right */}
            <div style={{
                marginLeft: isDevBuild ? 0 : 'auto',
                backgroundColor: 'white'
            }}>
                <LocaleSwitcher/>
            </div>
        </Header>
    );
};

export default HeaderMenu;