# Screening drops only on hard facts, plus one "not remote" rule

Reading every result in full was too costly (100 LinkedIn results in one board run), but dropping
results on guesses loses good leads. We decided `screen_leads.py` drops a result only on a stated
fact (duplicate, over 30 days old, pay below the minimum, stated onsite, hybrid elsewhere, a
skipped title word) and keeps everything in doubt with a mark. The one exception, approved by the
operator: a result that never says remote or work from home and names an office place outside the
country and outside "Hybrid OK in" is dropped. On the first real search it cut the results to read
from 97 to 28 without losing any lead logged by hand. Himalayas pay is never used for dropping,
because its pay period field proved wrong.
