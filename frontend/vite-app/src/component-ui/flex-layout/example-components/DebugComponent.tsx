import React, {useState} from "react";
import {TabNode} from "flexlayout-react";
import {useLayout} from "../flex-layout-context/LayoutManagerContext.tsx";
import {Button, Col, Descriptions, Input, notification, Row, Space, Typography} from "antd"
import {
    ApiTarget,
    getErrorMessage,
    getRandomNumber,
    getTunneledRandomNumber
} from "../../../api-handler/base-data-requests.ts";


interface DebugWidgetProps {
    currNode: TabNode; // Define the type of the parameter you want to pass
}

const DebugWidget: React.FC<DebugWidgetProps> = ({currNode}) => {

    const {Title} = Typography;

    const {changeName, changeTabComponent} = useLayout();
    const [currName, setCurrName] = useState<string>(currNode.getName())


    const handleChangeButton = () => {
        console.log("changeName", currName)
        changeName(currNode.getId(), currName);
    };

    const handleTybChangePress = () => {
        changeTabComponent(currNode.getId(), "default")
    }

    const [loading, setLoading] = useState(false);

    const testConnection = async (target: ApiTarget) => {
        setLoading(true);

        try {
            const result = await getRandomNumber(target);

            console.log("Received: " + result.randomNumber)

            notification.success({
                message: 'Connection Successful',
                description: `Random number: ${result.randomNumber}`,
            });
        } catch (error: unknown) {
            const errorMessage = getErrorMessage(error);

            notification.error({
                message: 'Connection Failed',
                description: errorMessage,
            });

            console.error('Error fetching random number:', errorMessage);
        } finally {
            setLoading(false);
        }
    };

    const testTunneledConnection= async () => {
        setLoading(true);

        try {
            const result = await getTunneledRandomNumber();

            console.log("Received: " + result.randomNumber)

            notification.success({
                message: 'Connection Successful',
                description: `Random number: ${result.randomNumber}`,
            });
        } catch (error: unknown) {
            const errorMessage = getErrorMessage(error);

            notification.error({
                message: 'Connection Failed',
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
                        <Descriptions.Item label="Name">{currNode.getName()}</Descriptions.Item>
                        <Descriptions.Item label="ID">{currNode.getId()}</Descriptions.Item>
                        <Descriptions.Item label="Component Type">{currNode.getComponent()}</Descriptions.Item>
                        <Descriptions.Item label="Height">{currNode.getRect().height}</Descriptions.Item>
                        <Descriptions.Item label="Width">{currNode.getRect().width}</Descriptions.Item>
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
                    <Button type="primary" onClick={() => {testConnection('backend')}} loading={loading}>
                        Test Connection (Back End)
                    </Button>
                </Col>
                <Col span={12} md={8} style={{marginTop: '20px'}}>
                    <Button type="primary" onClick={() => {testConnection('opt')}} loading={loading}>
                        Test Connection (Optimization)
                    </Button>
                </Col>
                <Col span={12} md={8} style={{marginTop: '20px'}}>
                    <Button type="primary" onClick={testTunneledConnection} loading={loading}>
                        Test Connection (Back End through Optimization)
                    </Button>
                </Col>
            </Row>

            <Row>
                <Col span={12} md={8} style={{marginTop: '20px'}}>
                    <Button
                        type="default"
                        onClick={handleTybChangePress}
                        icon={<i className="bi bi-plus-circle"/>}
                    >
                        Change Component Type to "default"
                    </Button>
                </Col>
            </Row>
        </div>
    );
}

export default DebugWidget;