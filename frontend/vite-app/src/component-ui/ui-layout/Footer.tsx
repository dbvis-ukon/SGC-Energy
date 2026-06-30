import React from 'react';
import {Layout} from 'antd';


const {Footer} = Layout;

const MainFooter: React.FC = () => {

    return (
        <Footer style={{
            display: 'flex',
            alignItems: 'center',
            backgroundColor: 'white',
            color: 'white',
            padding: 0,
            height: "64px" // default
        }}>

        </Footer>);
};

export default MainFooter;