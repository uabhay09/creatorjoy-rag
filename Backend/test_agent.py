import sys

from services import memory
from services.agent import prepare
from services.llm import stream_answer

video_id = sys.argv[1]
session = 'test-session'


def ask(question: str) -> None:
    history = memory.get_history(session)
    state = prepare(question, history, [video_id])
    print('\nQ:', question)
    print('   standalone ->', state['standalone_question'])
    if state.get('no_context'):
        answer = 'Nothing relevant was found.'
    else:
        answer = ''.join(stream_answer(question, state['contexts'], history))
    print('A:', answer)
    memory.add_turn(session, question, answer)


ask('Who is the creator of this video?')
ask('How many views does he have?')
ask('What is the primary topic they discuss?')