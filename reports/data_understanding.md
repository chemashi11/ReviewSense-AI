# ReviewSense AI — Dataset Understanding

## Project and dataset overview

ReviewSense AI analyzes movie reviews and their sentiment labels. This report was generated from `data/raw/IMDB Dataset.csv` by `src/inspect_data.py`. The source CSV is read for analysis and is not modified.

## Dataset dimensions

- **Rows:** 50,000
- **Columns:** 2

## Column descriptions

| Column | Description |
|---|---|
| `review` | Movie review text. |
| `sentiment` | Review label, expected to be positive or negative. |

## Data quality findings

- **Data types:** `review`: `str`, `sentiment`: `str`
- **Empty or whitespace-only reviews:** 0 (null review cells are counted as empty here)
- **Rows with at least one missing value:** 0

## Missing value analysis

| Column | Missing values |
|---|---:|
| `review` | 0 |
| `sentiment` | 0 |

## Duplicate analysis

There are **418 exact duplicate rows** (all columns match). Duplicate rows were counted and left in the source data.

## Sentiment distribution

| Sentiment | Count | Percentage |
|---|---:|---:|
| positive | 25,000 | 50.00% |
| negative | 25,000 | 50.00% |

Percentages use all dataset rows as the denominator, including rows with a missing sentiment value if present.

## Review length analysis

Lengths are calculated from non-missing review cells; whitespace is preserved and words are counted by splitting on whitespace. Empty but non-null reviews are included.

| Measure | Characters | Words |
|---|---:|---:|
| Minimum | 32 | 4 |
| Maximum | 13,704 | 2,470 |
| Average | 1,309.43 | 231.16 |
| Median | — | 173.00 |

## HTML tag findings

- Reviews containing an HTML tag: **29,202**
- Reviews containing an HTML break tag (`<br>`, `<br/>`, or spacing/case variants): **29,200**

## Sample review examples

### Positive reviews

1. One of the other reviewers has mentioned that after watching just 1 Oz episode you'll be hooked. They are right, as this is exactly what happened with me.<br /><br />The first thing that struck me about Oz was its brutality and unflinching scenes of violence, which set in right from the word GO. Trust me, this is not a show for the faint hearted or timid. This show pulls no punches with regards to drugs, sex or violence. Its is hardcore, in the classic use of the word.<br /><br />It is called OZ as that is the nickname given to the Oswald Maximum Security State Penitentary. It focuses mainly on Emerald City, an experimental section of the prison where all the cells have glass fronts and face inwards, so privacy is not high on the agenda. Em City is home to many..Aryans, Muslims, gangstas, Latinos, Christians, Italians, Irish and more....so scuffles, death stares, dodgy dealings and shady agreements are never far away.<br /><br />I would say the main appeal of the show is due to the fact that it goes where other shows wouldn't dare. Forget pretty pictures painted for mainstream audiences, forget charm, forget romance...OZ doesn't mess around. The first episode I ever saw struck me as so nasty it was surreal, I couldn't say I was ready for it, but as I watched more, I developed a taste for Oz, and got accustomed to the high levels of graphic violence. Not just violence, but injustice (crooked guards who'll be sold out for a nickel, inmates who'll kill on order and get away with it, well mannered, middle class inmates being turned into prison bitches due to their lack of street skills or prison experience) Watching Oz, you may become comfortable with what is uncomfortable viewing....thats if you can get in touch with your darker side.

2. A wonderful little production. <br /><br />The filming technique is very unassuming- very old-time-BBC fashion and gives a comforting, and sometimes discomforting, sense of realism to the entire piece. <br /><br />The actors are extremely well chosen- Michael Sheen not only "has got all the polari" but he has all the voices down pat too! You can truly see the seamless editing guided by the references to Williams' diary entries, not only is it well worth the watching but it is a terrificly written and performed piece. A masterful production about one of the great master's of comedy and his life. <br /><br />The realism really comes home with the little things: the fantasy of the guard which, rather than use the traditional 'dream' techniques remains solid then disappears. It plays on our knowledge and our senses, particularly with the scenes concerning Orton and Halliwell and the sets (particularly of their flat with Halliwell's murals decorating every surface) are terribly well done.

3. I thought this was a wonderful way to spend time on a too hot summer weekend, sitting in the air conditioned theater and watching a light-hearted comedy. The plot is simplistic, but the dialogue is witty and the characters are likable (even the well bread suspected serial killer). While some may be disappointed when they realize this is not Match Point 2: Risk Addiction, I thought it was proof that Woody Allen is still fully in control of the style many of us have grown to love.<br /><br />This was the most I'd laughed at one of Woody's comedies in years (dare I say a decade?). While I've never been impressed with Scarlet Johanson, in this she managed to tone down her "sexy" image and jumped right into a average, but spirited young woman.<br /><br />This may not be the crown jewel of his career, but it was wittier than "Devil Wears Prada" and more interesting than "Superman" a great comedy to go see with friends.

### Negative reviews

1. Basically there's a family where a little boy (Jake) thinks there's a zombie in his closet & his parents are fighting all the time.<br /><br />This movie is slower than a soap opera... and suddenly, Jake decides to become Rambo and kill the zombie.<br /><br />OK, first of all when you're going to make a film you must Decide if its a thriller or a drama! As a drama the movie is watchable. Parents are divorcing & arguing like in real life. And then we have Jake with his closet which totally ruins all the film! I expected to see a BOOGEYMAN similar movie, and instead i watched a drama with some meaningless thriller spots.<br /><br />3 out of 10 just for the well playing parents & descent dialogs. As for the shots with Jake: just ignore them.

2. This show was an amazing, fresh & innovative idea in the 70's when it first aired. The first 7 or 8 years were brilliant, but things dropped off after that. By 1990, the show was not really funny anymore, and it's continued its decline further to the complete waste of time it is today.<br /><br />It's truly disgraceful how far this show has fallen. The writing is painfully bad, the performances are almost as bad - if not for the mildly entertaining respite of the guest-hosts, this show probably wouldn't still be on the air. I find it so hard to believe that the same creator that hand-selected the original cast also chose the band of hacks that followed. How can one recognize such brilliance and then see fit to replace it with such mediocrity? I felt I must give 2 stars out of respect for the original cast that made this show such a huge success. As it is now, the show is just awful. I can't believe it's still on the air.

3. Encouraged by the positive comments about this film on here I was looking forward to watching this film. Bad mistake. I've seen 950+ films and this is truly one of the worst of them - it's awful in almost every way: editing, pacing, storyline, 'acting,' soundtrack (the film's only song - a lame country tune - is played no less than four times). The film looks cheap and nasty and is boring in the extreme. Rarely have I been so happy to see the end credits of a film. <br /><br />The only thing that prevents me giving this a 1-score is Harvey Keitel - while this is far from his best performance he at least seems to be making a bit of an effort. One for Keitel obsessives only.

## Initial observations and potential preprocessing requirements

- Review text can contain markup; consider removing or converting HTML tags during a later preprocessing stage.
- Check the reported missing and empty review counts before deciding how to handle incomplete records.
- Exact duplicates are reported for awareness and have not been removed.
- Review lengths vary; later analysis may benefit from examining unusually short or long reviews.
- Sentiment labels should be checked for spelling, capitalization, and unexpected values before modeling.

No text preprocessing or model training is performed by this inspection script.
