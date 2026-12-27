#! python
"""Extended rpm state module.
This module implements extra states related to the rpm module.

Version: 0.2.0

TODO:
- everything

Refs:
"""

from logging import getLogger

LOGGER = getLogger(__name__)


def _check_keys(name, key_path=None, key_content=None):
	"""Check keys
	Inspect the provided key file (path or URL) or content and compare it with the RPM database.

	:param name: the state name
	:param key_path: path or URL (file://, salt://, http://, https://, ...) of the key file
	:param key_content: the key itself, as text
	:return: a tuple of (ret, present, missing); present and missing are sorted lists of rpm key names, or None if the keys couldn't be inspected (ret then holds the failure)
	"""

	ret = {
		'name': name,
		'result': False,
		'changes': {},
		'comment': '',
	}

	if (key_path is None) == (key_content is None):
		ret['comment'] = 'You must provide either key_path or key_content, but not both'
		return ret, None, None

	try:
		keys = __salt__['rpm_.key_details'](key_file=key_path, key_content=key_content)
		installed = __salt__['rpm_.list_gpg_keys']()
	except Exception as error:
		ret['comment'] = 'Unable to inspect the key: {}'.format(error)
		return ret, None, None

	present = sorted(key for key in keys if key in installed)
	missing = sorted(key for key in keys if key not in installed)
	return ret, present, missing


def imported_gpg_key(name, key_path=None, key_content=None):
	"""Import GPG key
	Make sure that the keys in the provided key file (path or URL) or content are imported into the RPM database.
	"""

	ret, present, missing = _check_keys(name, key_path=key_path, key_content=key_content)
	if missing is None:
		return ret

	if not missing:
		ret['result'] = True
		ret['comment'] = 'The keys are already in the RPM database: {}'.format(', '.join(present))
	elif __opts__['test']:
		ret['result'] = None
		ret['comment'] = 'The keys would be added to the RPM database: {}'.format(', '.join(missing))
		ret['changes'] = {'added': missing}
	else:
		try:
			__salt__['rpm_.import_gpg_key'](key_file=key_path, key_content=key_content)
		except Exception as error:
			ret['comment'] = str(error)
		else:
			ret['result'] = True
			ret['comment'] = 'Keys added to the RPM database: {}'.format(', '.join(missing))
			ret['changes'] = {'added': missing}

	return ret


def removed_gpg_key(name, key_path=None, key_content=None):
	"""Remove GPG key
	Make sure that the keys in the provided key file (path or URL) or content are not in the RPM database.
	"""

	ret, present, missing = _check_keys(name, key_path=key_path, key_content=key_content)
	if present is None:
		return ret

	if not present:
		ret['result'] = True
		ret['comment'] = 'The keys are already absent from the RPM database: {}'.format(', '.join(missing))
	elif __opts__['test']:
		ret['result'] = None
		ret['comment'] = 'The keys would be removed from the RPM database: {}'.format(', '.join(present))
		ret['changes'] = {'removed': present}
	else:
		try:
			removed = __salt__['rpm_.remove_gpg_key'](key_file=key_path, key_content=key_content)
		except Exception as error:
			ret['comment'] = str(error)
		else:
			ret['result'] = True
			ret['comment'] = 'Keys removed from the RPM database: {}'.format(', '.join(removed))
			ret['changes'] = {'removed': removed}

	return ret
