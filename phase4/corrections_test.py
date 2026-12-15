"""Negative controls for the two December reviews. No edits to the archive."""
import json
from .archive import DATA,read
from .ledger import validate


def load(key):
    return json.loads((DATA/(key+'.json')).read_text())


def check():
    # Work on decoded, in-memory values so a manifest refresh cannot hide a fault.
    mutations=[
        ('phase_outcomes',[55,'pair_on_clocks'],'1300000'),
        ('phase_outcomes',[30,'direct_off_clocks'],'196919'),
        ('shield_transfer',[6,'loud_rescues'],'59'),
        ('shield_extended',[0,'trips'],'9999'),
        ('claims',[6,'denominator'],'128 of 128 triggered runs reached restoration'),
        ('claims',[7,'margin_or_first_failure'],'3 open clean decisions suffice'),
        ('restore',[0,'blocks',0,'sndr_delta_db'],-.1),
        ('thresholds',['quiet_phase_upper',0,1],'4.100000'),
        ('spectra_ext_joint',[0,'snr4'],'76.12'),
        ('spectra_joint',[0,'snr4'],'76.12'),
        ('devices_summary',['first_transition',0,'cerr_ps'],.5),
        ('gm_holdout',['case','max_error'],1.e-5),
        ('rc_unseen',['max_abs_error'],.001),
        ('induction',[0,'status'],'proved'),
        ('timing_checks',['omitted_copy_motion_max_error'],.001),
        ('proof',['nominal_pair',0,'abs_flash_plus_shift_upper'],'1.048355944751'),
        ('reentry',['direct','bounds','flash','total'],'0.747410912'),
        ('folding',['cross_power'],0.),
        ('diagnostics',['recovery','direct','pairs_by_end','2'],58),
        ('flash_outcomes',[0,'first32'],'13')]
    validate(read('claims'),read,load)
    for name,path,value in mutations:
        def change(get):
            def wrapped(k):
                obj=get(k)
                if k==name:
                    loc=obj
                    for part in path[:-1]:
                        loc=loc[part]
                    loc[path[-1]]=value
                return obj
            return wrapped
        get,fetch=change(read),change(load)
        try:
            validate(get('claims'),get,fetch)
        except ValueError:
            continue
        raise ValueError('undetected mutation '+name)
    print('Rejected',len(mutations),'mutations without using the manifest.')


if __name__=='__main__':
    check()
