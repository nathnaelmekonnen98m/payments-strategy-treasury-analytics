def project(inputs,weekly):
    """Independent numeric engine for workbook caches and report plots."""
    v,g,f,c,o,b,floor,carry=inputs
    scale=84/365 if weekly else 1
    lag=2/7 if weekly else 24/365
    for t in range(1,14 if weekly else 13):
        x=v*(1+g)**(t*scale)*scale
        gp=x*(f-c)
        cash=gp*(1-lag)+carry
        carry=gp*lag
        b+=cash-o*scale
        yield [x,x*f,x*c,gp,cash,o*scale,cash-o*scale,b,max(0,floor-b)]
