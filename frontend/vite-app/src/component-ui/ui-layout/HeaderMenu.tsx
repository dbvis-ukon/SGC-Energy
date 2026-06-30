import React from 'react';
import {Layout} from 'antd';
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";
import {LocaleSwitcher} from "./LocaleSwitcher.tsx";

const {Header} = Layout;

const HeaderMenu: React.FC = () => {

    const { t, tl} = useTranslationContext()

    return (
        <Header style={{
            display: 'flex',
            alignItems: 'center',
            backgroundColor: '#C25964',
            color: 'white',
            padding: 0,
            height: "64px" // default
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
                <a
                  target="_blank"
                  rel="noopener noreferrer"
                  style={{ color: 'inherit', textDecoration: 'none', fontWeight: 'bold' }}
                >
                    {t(tl.header.title)}
                </a>
                <a
                   target="_blank"
                   rel="noopener noreferrer"
                   style={{ color: 'inherit', textDecoration: 'none', fontWeight: 'normal' }}
                >
                    {t(tl.header.subtitle)}
                </a>
              </span>
            </div>

            {/* Debug */}
            {/*<Button*/}
            {/*    className="btn btn-outline-secondary button-style me-3"*/}
            {/*    onClick={handleAddTab}*/}
            {/*    style={{marginLeft: '30px', visibility: "hidden"}}*/}
            {/*>*/}
            {/*    <i className="bi bi-plus-circle"></i>*/}
            {/*    Add Debug Component*/}
            {/*</Button>*/}

            {/* Logo banner — pushed to the far right */}
            <div style={{
                marginLeft: 'auto',
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                backgroundColor: 'white',
                height: '64px',
                padding: '8px 16px',
            }}>
                <LocaleSwitcher />
            </div>
        </Header>
    );
};

export default HeaderMenu;