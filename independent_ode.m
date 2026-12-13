function out = independent_ode(mode, forced, dc, peak, cycles, tol)
%INDEPENDENT_ODE Piecewise ODE45 check of the normalized 640 MHz loop.
% See tools/check_octave.py for the GNU Octave regression against Python.
% Run independent_ode() for a 256-sample closed-loop sine.
% Run independent_ode('ideal',[1 zeros(1,63)],0,0) for a pulse.
% A nonempty forced vector replaces the decisions and sets record length.
% All frequencies are cycles per modulator clock and times are in periods.
if nargin < 1, mode = 'ideal'; end
if nargin < 2, forced = []; end
if nargin < 3, dc = 0; end
if nargin < 4, peak = 0.5; end
if nargin < 5, cycles = 1/160; end
if nargin < 6, tol = 1e-10; end
if isempty(forced)
    n = 256;
else
    n = numel(forced);
end
% The coefficients below come from the Python sparse design-curve fit.
p = 0.5835476298097603;
q = 1.6408541485123211;
r = 2.2737499890145325;
D = 0.9429243010193566;
omega = 2*pi*15.5/640;
direct = 0;
difference = 0;
switch mode
    case 'ideal'
        direct = D;
    case 'rz'
        difference = 2*D;
    case 'rz_refit'
        q = q + D*omega^2;
        r = r - D*omega*tan(omega/4);
        difference = D*omega/sin(omega/2);
    case 'half_area'
        difference = D;
    case 'none'
        difference = 0;
    otherwise
        error('Unknown feedback mode')
end
options = odeset('RelTol',tol,'AbsTol',tol/100,'MaxStep',0.125);
x = zeros(3,1);
old = 0;
boundaries = (-14:2:14)/15;
out.state = zeros(n+1,3);
out.v = zeros(n,1);
out.codes = zeros(n,1);
for k = 1:n
    v = x(3) - direct*old;
    if isempty(forced)
        level = (2*sum(v >= boundaries) - 15)/15;
    else
        level = forced(k);
    end
    out.v(k) = v;
    out.codes(k) = level;
    main = [old level];
    for j = 1:2
        start = k-1+(j-1)/2;
        a = main(j);
        drive = r*a + difference*(a-old);
        % DAC levels stay fixed throughout this subproblem.
        rhs = @(t,s) [dc + peak*sin(2*pi*cycles*t) - a; ...
                      p*s(1) - omega^2*s(3); ...
                      s(2) + q*s(1) - drive];
        [~,trajectory] = ode45(rhs,[start start+0.5],x,options);
        x = trajectory(end,:).';
    end
    out.state(k+1,:) = x.';
    old = level;
end
end
