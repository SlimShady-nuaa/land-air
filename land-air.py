
# ch2：7个飞行阶段，环境因素及飞行参数

class Section2_Environment:
    # 1. eVTOL 飞行阶段参数 (Table 2)

    # 阶段 1: 垂直爬升 (Vertical climb) - 固定耗时
    T_1 = 30.0  # 秒
    P_1 = 345.0  # 功率 kW
    [cite_start]
    H_VERT = 50 * 0.3048  # 垂直起降高度 (50 feet 转米)

    # 阶段 2:  固定耗时
    T_2 = 10.0
    P_2 = 345.0

    # 阶段 3: 爬升 - 时间取决于巡航高度
    P_3 = 310.5
    V_CLIMB = 56 * 1.852 / 3.6  # 速度转换: 节(kt) -> 米/秒 (m/s)

    # 阶段 4: 巡航 - 时间取决于距离
    P_4 = 264.0
    V_CRUISE = 98 * 1.852 / 3.6

    # 阶段 5: 下降  - 时间取决于巡航高度
    P_5 = 124.2
    V_DESCENT = 56 * 1.852 / 3.6

    # 阶段 6:  固定耗时
    T_6 = 40.0
    P_6 = 345.0

    # 阶段 7: 垂直下降- 固定耗时
    T_7 = 30.0
    P_7 = 345.0

    # 2. 排队论参数 (对应 2.1 节)
    #服务率 mu：假设为垂直爬升时间的倒数
    MU = 1.0 / T_1

    # 3. 排放参数 (对应 Eq. 12-13)
    # 假设每消耗 1 kWh 电力产生的等效 CO2 (kg/kWh)
    EMISSION_FACTOR = 0.5


class Section2_Impedance:#对应论文 2.1 节：不同类型路段的阻抗函数 (Page 5-6)

    @staticmethod
    def calc_queue_impedance(flow_veh_h, capacity):#公式（1）-（3）点排队模型

        if capacity <= 0: return 1e12

        lam = flow_veh_h / 3600.0
        mu = Section2_Environment.MU

        rho = lam / (mu * capacity)# 计算负荷率

        # 强制约束: 稳态排队要求 rho < 1。代码中为了防止报错，设上限 0.999？？？
        if rho >= 0.999: rho = 0.999

        c = capacity
        # 公式（3）
        try:
            p0_num = 1 - rho
            p0_den = 1 - (rho ** (c + 1))
            P0 = p0_num / p0_den
        except:
            P0 = 0.0

        #公式（2）
        try:
            term1 = rho / (1 - rho)
            term2_num = (c + 1) * (rho ** (c + 1))
            term2_den = 1 - (rho ** (c + 1))
            Lq = max(0, term1 - (term2_num / term2_den))
        except:
            Lq = term1

        # 公式(1)
        denom = mu * (1 - P0)
        if denom < 1e-9: return 3600.0  # 防止除以0

        t_wait = Lq / denom
        return t_wait

    @staticmethod
    def calc_flight_metrics(dist_meters, altitude_meters):#公式(5)-(11)：eVTOL 飞行时间与能耗计算

        env = Section2_Environment

        # 1. 计算固定阶段 (1, 2, 6, 7) 的时间和能耗
        t_fix = env.T_1 + env.T_2 + env.T_6 + env.T_7
        e_fix_kws = (env.P_1 * env.T_1 + env.P_2 * env.T_2 +
                     env.P_6 * env.T_6 + env.P_7 * env.T_7)

        # 2. 计算高度相关阶段 (3 Climb,  5 Descent)
        delta_h = max(0, altitude_meters - env.H_VERT)

        t3 = delta_h / env.V_CLIMB
        e3_kws = env.P_3 * t3

        t5 = delta_h / env.V_DESCENT
        e5_kws = env.P_5 * t5

        # 3. 计算距离相关阶段（4 Cruise)
        t4 = dist_meters / env.V_CRUISE
        e4_kws = env.P_4 * t4


        # 总时间
        total_time = t_fix + t3 + t4 + t5

        # 总能耗 (转换为 kWh)
        total_energy_kwh = (e_fix_kws + e3_kws + e4_kws + e5_kws) / 3600.0

        return total_time, total_energy_kwh