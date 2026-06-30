from app.data_models.retrofit_model import EnvelopeBase, RetrofitEnvelopeElement, RetrofitHeatingSystemType, \
    DistributionElements, RetrofitDomesticHotWaterSystemType, RetrofitData, EnvelopeElement, SurfaceArea, Orientation, \
    HeatingSystem, LengthFactorsDistribution, DomesticHotWaterSystem, InputHouseData
from app.data_provider.processing.processing_constants.retrofit_constants import SELECTION_NONE, SELECTION_ALL

def get_custom_retrofit_data(new_id: int, name: str = "Custom") -> RetrofitData:
    return (
        RetrofitData(
            id=new_id,
            name=name,
            envl=RETROFIT_ENVELOPE,
            U_TB = 0.05,
            n_50 = None,
            q_50 = 3.0,
            h = RETROFIT_HEATING,
            w = RETROFIT_HOT_WATER,
            pre_applied=SELECTION_NONE,
            to_apply=SELECTION_ALL,
        )
    )

def get_custom_house_input_data(new_id: int, name: str = "Custom") -> InputHouseData:
    return InputHouseData(
        id=new_id,
        name=name,
        iwu_age="E",                                            # TODO
        iwu_size='MFH',                                         # TODO
        A_living=500,                                           # TODO
        delta_temp_EMS=0.0, # difference of temperature due to energy management system in Celsius (C°)
        f_adapt=1.0, # adaptive factor for energy management system
        h_room=2.5, # height of room in Meter (m)               # TODO
        n_f=3,  # number of (heated) floors                     # TODO
        n_hu=6,  # number of housing units                      # TODO
        n_50=None,  # air change rate at a pressure difference of 50 Pascal in per Hour (1/h)
        q_I=90,  # internal energy sources in Watt Hours per Square Meter and Day (Wh/(m^2*d))
        q_50=6.0,  # area based air permeability at a pressure of 50 Pascal in Cubic Meter per Square Meter and Hour (m^3/(m^2*h))
        U_TB=0.1, # thermal transmittance of thermal bridges in Watt per Square Meter and Kelvin (W/(m^2*K))
        V_e=1250,  # gross room volume in Cubic Meter (m^3)     # TODO
        L_char=None,  # characteristic length of building in Meter (m)
        W_char=None,  # characteristic width of building in Meter (m)
        envl=HOUSE_ENVELOPE,
        h=HOUSE_HEATING,
        w=HOUSE_HOT_WATER
    )



RETROFIT_ENVELOPE: EnvelopeBase[RetrofitEnvelopeElement] = EnvelopeBase[RetrofitEnvelopeElement](
            roof=RetrofitEnvelopeElement(lam=None, d=0.3, U=0.1393604643914414, g=None, loc_ins='int', spec='accessible'),
            ext_wall=RetrofitEnvelopeElement(lam=None, d=0.24, U=0.1297147048604409, g=None, loc_ins='ext', spec=None),
            basem_wall=RetrofitEnvelopeElement(lam=None, d=0.12, U=0.2296964725184578, g=None, loc_ins='int', spec=None),
            floor=RetrofitEnvelopeElement(lam=None, d=0.12, U=0.2296964725184578, g=None, loc_ins='int', spec=None),
            window=RetrofitEnvelopeElement(lam=None, d=None, U=0.8, g=0.5, loc_ins='alt', spec=None),
            roof_window=RetrofitEnvelopeElement(lam=None, d=None, U=0.8, g=0.5, loc_ins='alt', spec='MFH'),
            door=RetrofitEnvelopeElement(lam=None, d=None, U=0.8, g=None, loc_ins='ext', spec='MFH')
)

RETROFIT_HEATING: RetrofitHeatingSystemType = RetrofitHeatingSystemType(
            U=DistributionElements(D=0.2, V=0.255, C=0.255),
            delta_temp_ce=1.0,
            f_hydr=1.02,
            temp_S=55.0,
            temp_R=45.0
)

RETROFIT_HOT_WATER: RetrofitDomesticHotWaterSystemType = RetrofitDomesticHotWaterSystemType(
            U=DistributionElements(D=0.2, V=0.255, C=0.255)
)


HOUSE_HEATING = HeatingSystem(
        U=DistributionElements(D=0.4,V=0.4,C=0.4),
        c=LengthFactorsDistribution(c1=30.0, c2=0.17, c3=1.05, c4=None, c5=0.008, c6=1.12, c7=0.3,c8=1.11, c9=None),
        t_op_day=17.0,
        delta_temp_ce=1.5,
        net_type='IIa',
        f_hydr=1.06,
        temp_S=70.0,
        temp_R=55.0,
        n=1.3,
        storage_zone='unheated',
        generator_zone='unheated',
        storage=False
    )

HOUSE_HOT_WATER = DomesticHotWaterSystem(
        U=DistributionElements(D=0.4,V=0.4,C=0.4),
        c=LengthFactorsDistribution(c1=None, c2=0.035, c3=1.5, c4=None, c5=0.36, c6=0.58,c7=None, c8=0.09, c9=1.0),
        circulation='with_c',
        generator_zone='unheated',
        net_type=2,
        nu_s=0.95,
        storage_age=1958,
        storage_zone='unheated',
        Q_w_b_fixed=None
    )

HOUSE_ENVELOPE: EnvelopeBase[EnvelopeElement] = EnvelopeBase[EnvelopeElement](
        roof=EnvelopeElement(
            A=SurfaceArea(
                total=166.66,
                av=None,
                share=None,
                orientation=Orientation(
                    horizontal=0.0,
                    south=0.0,
                    southeast=0.0,
                    southwest=0.0,
                    east=0.0,
                    west=0.0,
                    northwest=0.0,
                    northeast=0.0,
                    north=0.0
                )
            ),
            U=0.8,
            F_X=0.8,
            F_X_time=None,
            g=None
        ),
        ext_wall=EnvelopeElement(
            A=SurfaceArea(
                total=447.2,
                av=None,
                share=None,
                orientation=Orientation(
                    horizontal=0.0,
                    south=111.8,
                    southeast=0.0,
                    southwest=0.0,
                    east=111.8,
                    west=111.8,
                    northwest=0.0,
                    northeast=0.0,
                    north=111.8
                )
            ),
            U=1.2,
            F_X=1.0,
            F_X_time=None,
            g=None
        ),
        basem_wall=EnvelopeElement(
            A=SurfaceArea(
                total=0.0,
                av=None,
                share=None,
                orientation=Orientation(
                    horizontal=0.0,
                    south=0.0,
                    southeast=0.0,
                    southwest=0.0,
                    east=0.0,
                    west=0.0,
                    northwest=0.0,
                    northeast=0.0,
                    north=0.0
                )
            ),
            U=0.0,
            F_X=0.8,
            F_X_time=None,
            g=None
        ),
        floor=EnvelopeElement(
            A=SurfaceArea(
                total=166.66,
                av=None,
                share=None,
                orientation=None
            ),
            U=1.6,
            F_X=0.8,
            F_X_time=None,
            g=None
        ),
        window=EnvelopeElement(
            A=SurfaceArea(
                total=115.51049005344825,
                av=2.83,
                share=0.1990016195252791,
                orientation=Orientation(
                    horizontal=0.0,
                    south=28.827374604431927,
                    southeast=0.0,
                    southwest=0.0,
                    east=29.03632630493347,
                    west=28.83732468540819,
                    northwest=0.0,
                    northeast=0.0,
                    north=28.809464458674654
                )
            ),
            U=3.0,
            F_X=1.0,
            F_X_time=None,
            g=0.75
        ),
        roof_window=EnvelopeElement(
            A=SurfaceArea(
                total=0.0,
                av=1.04,
                share=0.02,
                orientation=Orientation(
                    horizontal=0.0,
                    south=0.0,
                    southeast=0.0,
                    southwest=0.0,
                    east=0.0,
                    west=0.0,
                    northwest=0.0,
                    northeast=0.0,
                    north=0.0
                )
            ),
            U=3.0,
            F_X=1.0,
            F_X_time=None,
            g=0.75
        ),
        door=EnvelopeElement(
                A=SurfaceArea(
                    total=3.65,
                    av=None,
                    share=None,
                    orientation=Orientation(
                        horizontal=0.0,
                        south=3.65,
                        southeast=0.0,
                        southwest=0.0,
                        east=0.0,
                        west=0.0,
                        northwest=0.0,
                        northeast=0.0,
                        north=0.0
                    )
                ), U=3.0, F_X=1.0,
            F_X_time=None,
            g=None)
    )



