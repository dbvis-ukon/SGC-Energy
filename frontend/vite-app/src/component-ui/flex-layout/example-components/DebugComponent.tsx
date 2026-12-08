import React, {useState} from "react";
import {TabNode} from "flexlayout-react";
import {useLayout, useTabNodeRect, useTabNodeValue} from "../flex-layout-context/layout-hooks.ts";
import {LayoutTab} from "../flex-layout-context/layout-tabs.ts";
import {Button, Col, Descriptions, Input, notification, Row, Space, Typography} from "antd"
import {ApiTarget, getErrorMessage, getRandomNumber,} from "../../../api-handler/base-data-requests.ts";


interface DebugWidgetProps {
    currNode: TabNode; // Define the type of the parameter you want to pass
}

const DebugWidget: React.FC<DebugWidgetProps> = ({currNode}) => {

    const {Title} = Typography;

    const {changeName, changeTabComponent} = useLayout();
    const currNodeName = useTabNodeValue(currNode, (node) => node.getName());
    const currNodeComponentType = useTabNodeValue(currNode, (node) => node.getComponent());
    const {width, height} = useTabNodeRect(currNode);

    const [currName, setCurrName] = useState<string>(currNodeName)


    const handleChangeButton = () => {
        changeName(currNode.getId(), currName);
    };

    const handleTypeChangePress = () => {
        changeTabComponent(currNode.getId(), LayoutTab.Home)
    }

    const [loading, setLoading] = useState(false);

    const testConnection = async (target: ApiTarget) => {
        setLoading(true);

        try {
            const result = await getRandomNumber(target);

            console.log("Received: " + result.randomNumber)

            notification.success({
                title: 'Connection Successful',
                description: `Random number: ${result.randomNumber}`,
            });
        } catch (error: unknown) {
            const errorMessage = getErrorMessage(error);

            notification.error({
                title: 'Connection Failed',
                description: errorMessage,
            });

            console.error('Error fetching random number:', errorMessage);
        } finally {
            setLoading(false);
        }
    };


    return (
        <div style={{padding: '16px'}}>
            <Row>
                <Col span={24}>
                    <Descriptions title="Node Details" bordered column={1}>
                        <Descriptions.Item label="Name">{currNodeName}</Descriptions.Item>
                        <Descriptions.Item label="ID">{currNode.getId()}</Descriptions.Item>
                        <Descriptions.Item label="Component Type">{currNodeComponentType}</Descriptions.Item>
                        <Descriptions.Item label="Height">{height}</Descriptions.Item>
                        <Descriptions.Item label="Width">{width}</Descriptions.Item>
                    </Descriptions>
                </Col>
            </Row>
            <Row>
                <Col span={12} md={8} style={{marginTop: '20px'}}>
                    <Title level={5}>Dynamic Changes to Tab</Title>
                    <Space.Compact style={{width: '80%'}}>
                        <Input
                            type="text"
                            id="nameInput"
                            placeholder="New Name"
                            value={currName}
                            onChange={(e) => setCurrName(e.target.value)}
                        />
                        <Button type="primary" onClick={handleChangeButton}>Change Name!</Button>
                    </Space.Compact>
                </Col>
            </Row>

            <Row>
                <Col span={12} md={8} style={{marginTop: '20px'}}>
                    <Button type="primary" onClick={() => {
                        testConnection('backend').then()
                    }} loading={loading}>
                        Test Connection (Back End)
                    </Button>
                </Col>
                <Col span={12} md={8} style={{marginTop: '20px'}}>
                    <Button type="primary" onClick={() => {
                        testConnection('opt').then()
                    }} loading={loading}>
                        Test Connection (Optimization)
                    </Button>
                </Col>
            </Row>

            <Row>
                <Col span={12} md={8} style={{marginTop: '20px'}}>
                    <Button type="default" onClick={handleTypeChangePress}>
                        Change Component Type to "{LayoutTab.Home}"
                    </Button>
                </Col>
            </Row>
        </div>
    );
}

export default DebugWidget;
